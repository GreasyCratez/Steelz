// sz_steel.h - Steelz as a plugin: MIDI, parameters, the sequencer grids, the screen. Shaped after our own gz_guitar.h.
//
// Threads: prepare() and reset() may come from the MPC's screen thread while process() runs, so they only leave a note.
// Changing a value by hand and loading a project look different: a load changes many parameters in one block. Only a lone change
// counts as a touch (a chord pad plays, a pattern knob writes its grid, a guitar brings its tuning and pickup); a load never
// makes a sound by itself. The last two parameters, behind the pictures, are the player's own: what the keys are (KEYS) and the
// chord they play. Programs stop before them.
//
// SPDX-License-Identifier: MIT
#pragma once

#include "gp_params.h"
#include "gp_bank.h"
#include "sz_models.h"
#include "sz_player.h"

namespace sz {

class Steel : public mpc::Plugin
{
public:
    explicit Steel(const mpc::PluginInfo& info) : mpc::Plugin(info)
    {
        using namespace gp;
        std::vector<float> seed((size_t)Count);
        for (int i = 0; i < Count; ++i)
        {
            mpc::Param d = descriptor(i);
            if ((i >= kSound && i < kShown) || (i >= kp1 && i <= kplatex)) d.automatable = false;
            addParam(d);
            seed[(size_t)i] = d.def;
            shownNow_[i] = d.def; last_[i] = d.def; p_[i] = d.def;
        }
        for (const auto& b : factoryBank)
        {
            std::vector<float> p = seed;
            bool strum = false, tab = false, move = false, song = false;
            for (int j = 0; j < b.count; ++j)
            {
                const int id = b.values[j].id;
                p[(size_t)id] = b.values[j].value;
                strum |= id >= ks01 && id < ka01; tab |= id >= kn601 && id < km101; move |= id >= km101 && id < kl1; song |= id >= kc1r && id <= kc8t;
            }
            auto put = [&p](int i, float v) { p[(size_t)i] = v; };
            if (!strum) strumGrid(pick(p[kstrumpat], kStrums), put);
            if (!tab) tabGrid(pick(p[kpickpat], kPickings), put);
            if (!move) moveGrid(pick(p[kmovepat], kMoves), put);
            if (!song) changes(pick(p[kprog], kSongs), pick(p[kkey], 12), put);
            p.resize((size_t)kShown);
            addProgram(b.name, p);
        }
    }

    bool formatValue(int i, float v, std::string& out) override
    {
        using namespace gp;
        if (i >= kShown) return false;
        if (i == kkeymode || i == kkeychord) return false;             // added after the picture-only ones, but read on screen
        if (i >= kSound || (i >= kp1 && i <= kf13)) { out.clear(); return true; }
        char b[24];
        if (i == kposition) { if (v < 0.5f) out = "Open"; else { std::snprintf(b, sizeof b, "Fret %d", (int)(v + 0.5f)); out = b; } return true; }
        if (i == koctave) { const int o = (int)std::lround(v); out = o < 0 ? "Down" : o > 0 ? "Up" : "As Tuned"; return true; }
        if (i == kslant && std::fabs(v) < 0.05f) { out = "Straight"; return true; }
        if (i == kpath) { out = v < 34 ? "Pedals" : v > 66 ? "Bar" : "Both"; std::snprintf(b, sizeof b, " %d", (int)(v + 0.5f)); out += b; return true; }
        const char* u = unitOf[i];
        if (!*u) return false;
        out = param(i).display(v) + " " + u;
        return true;
    }
    void prepare(double, int) override { clear_.store(true, std::memory_order_release); }
    void reset() override { clear_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        using namespace gp;
        if (ctx.numOutputs < 1) return;
        const float rate = ctx.sampleRate >= 16000 && ctx.sampleRate <= 192000 ? (float)ctx.sampleRate : 44100.0f;
        const bool fresh = clear_.exchange(false, std::memory_order_acq_rel) || rate != fs_;
        if (fresh)
        {
            fs_ = rate;
            strings_.prepare(rate); player_.prepare(rate); begin(rate);
            phase_ = 0; quiet_ = (int)(1.2f * rate); looks_ = 0; queueN_ = 0; std::memset(queued_, 0, sizeof queued_);
        }
        read(fresh);
        hands();
        double bpm = ctx.transport.bpm;
        if (!ctx.transport.tempoValid || !(bpm >= 20 && bpm <= 400)) bpm = 120;
        Clock c; c.playing = ctx.transport.playing; c.ppq = ctx.transport.ppqValid; c.bpm = bpm; c.pos = ctx.transport.ppqPos;
        player_.clock(c);
        derive(p_, bpm);

        int e = 0, done = 0;
        while (done < ctx.numFrames)
        {
            while (e < ctx.numMidiEvents && ctx.midi[e].sampleOffset <= done) midi(ctx.midi[e++]);
            if (phase_ == 0)
            {
                strings_.levels();
                strings_.set(feel_);
                player_.tick(strings_);
                strings_.tick(Player::kTick);
            }
            int n = std::min(Player::kTick - phase_, ctx.numFrames - done);
            if (e < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[e].sampleOffset - done));
            voice(l_ + fill_, r_ + fill_, n);
            fill_ += n; phase_ = (phase_ + n) % Player::kTick; done += n;
            if (fill_ > kChunk - Player::kTick || done >= ctx.numFrames)
            {
                after(l_, r_, fill_);
                std::memcpy(ctx.outputs[0] + done - fill_, l_, sizeof(float) * (size_t)fill_);
                if (ctx.numOutputs > 1) std::memcpy(ctx.outputs[1] + done - fill_, r_, sizeof(float) * (size_t)fill_);
                fill_ = 0;
            }
        }
        while (e < ctx.numMidiEvents) midi(ctx.midi[e++]);
        flush();
        show(ctx.numFrames);
    }

protected:
    // ---- the sound part ---------------------------------------------------------------------------------------------------------
    virtual void begin(float fs) = 0;                                  // audio thread: clear everything, allocate nothing
    virtual void derive(const float* p, double bpm) = 0;
    virtual void voice(float* l, float* r, int n) = 0;                 // up to kTick samples; calls strings_.run() for each
    virtual void after(float* l, float* r, int n) = 0;                 // effects, volume, limit
    virtual void flush() {}
    virtual int glow() { return 0; }

    float fs_ = 0, p_[gp::Count] = {}, cc11_ = 1;
    Strings strings_;
    Player player_;
    Strings::Feel feel_;

private:
    static constexpr int kShown = gp::kkeymode, kChunk = 128;          // kShown: one past the last picture
    static constexpr int kSwing = 6, kZones = 6;
    template <class Put> static void strumGrid(int which, Put put)
    {
        const char* s = strumPattern(which).s;
        for (int k = 0; k < 16; ++k) { put(gp::ks01 + k, (float)stepKind(s[k])); put(gp::ka01 + k, stepAccent(s[k]) ? 1.0f : 0.0f); }
    }
    template <class Put> static void tabGrid(int which, Put put)
    {
        uint8_t b[16];
        pickingBits(which, b);
        for (int i = 0; i < 6; ++i) for (int k = 0; k < 16; ++k) put(gp::kn601 + 16 * i + k, b[k] >> i & 1 ? 1.0f : 0.0f);
    }
    template <class Put> static void moveGrid(int which, Put put)
    {
        uint8_t b[16];
        moveBits(which, b);
        for (int i = 0; i < 6; ++i) for (int k = 0; k < 16; ++k) put(gp::km101 + 16 * i + k, b[k] >> i & 1 ? 1.0f : 0.0f);
    }
    template <class Put> static void changes(int which, int key, Put put)
    {
        const Song& s = song(which);
        for (int k = 0; k < 8; ++k)
        {
            put(gp::kc1r + 2 * k, (float)((key + s.chord[k][0]) % 12)); put(gp::kc1r + 2 * k + 1, (float)s.chord[k][1]);
            put(gp::kl1 + k, (float)(s.lane[k] - 1));
        }
        put(gp::ksonglen, (float)s.len);
    }

    // a value of ours: change it, and tell the MPC a few a block
    void put(int i, float v)
    {
        if (std::fabs(get(i) - v) > 1e-4f) set(i, v);
        p_[i] = last_[i] = v;
        if (!queued_[i]) { queued_[i] = true; queue_[queueN_++] = i; }
    }

    void read(bool fresh)
    {
        using namespace gp;
        int changed[8], n = 0;
        for (int i = 0; i < kSound; ++i)
        {
            float v = get(i);
            if (!std::isfinite(v)) v = param(i).def;
            p_[i] = v;
            if (v != last_[i]) { if (n < 8) changed[n] = i; ++n; last_[i] = v; }
        }
        const float set = get(kkeychord); const bool chosen = set != setOld_; setOld_ = set;
        if (fresh || n >= 6)                                           // a project or a program: take it as it is
        {
            if (n >= 6) quiet_ = std::max(quiet_, (int)(0.6f * fs_));
            player_.finger(strings_, 1 - p_[kplate], p_[kplatex], true);
            return;
        }
        auto write = [this](int i, float v) { if (std::fabs(p_[i] - v) > 1e-4f) put(i, v); };
        bool plate = false, neck = false;
        for (int q = 0; q < n; ++q)
        {
            const int i = changed[q];
            if (i >= kp1 && i <= kp8) tapped_[i - kp1] = true;
            else if (i == kplate || i == kplatex) plate = true;
            else if (i == kneckx || i == knecky) neck = true;
            else if (i == kstrumpat) strumGrid(pick(p_[i], kStrums), write);
            else if (i == kpickpat) tabGrid(pick(p_[i], kPickings), write);
            else if (i == kmovepat) moveGrid(pick(p_[i], kMoves), write);
            else if (i == kprog) changes(pick(p_[i], kSongs), pick(p_[kkey], 12), write);
            else if (i == kkey)                                        // the whole song moves to the new key
            {
                const int d = pick(p_[i], 12) - key_;
                for (int k = 0; k < 8; ++k) write(kc1r + 2 * k, (float)mod12(pick(p_[kc1r + 2 * k], 12) + d));
            }
            else if (i == kguitar) { const Model& m = model(pick(p_[i], kModels)); for (int k = 0; k < kLinked; ++k) write(linkedId[k], (float)m.value[k]); }
        }
        if (plate) player_.finger(strings_, 1 - p_[kplate], p_[kplatex], false);
        if (neck) player_.slide(strings_, p_[kneckx], p_[knecky], false);
        if (chosen && pick(get(kkeymode), kHandModes) != kHandChord) put(kkeymode, (float)kHandChord);
    }
    void hands()
    {
        using namespace gp;
        Hands& h = hands_;
        const float* p = p_;
        h.by = pick(get(kkeymode), kHandModes); h.set = pick(get(kkeychord), kTypes + 1);
        h.play = pick(p[kplay], kPlays); h.keys = pick(p[kkeys], kKeyModes); h.key = key_ = pick(p[kkey], 12); h.scale = pick(p[kscale], 4);
        h.tuning = pick(p[ktuning], kTunings); h.octave = std::min(1, std::max(-1, (int)std::lround(p[koctave]))); h.voicing = pick(p[kvoicing], kVoicings); h.position = pick(p[kposition], 13);
        h.hold = p[khold] > 0.5f; h.full = p[kfull] > 0.5f; h.day = p[korder] > 0.5f;
        for (int k = 0; k < 8; ++k) { h.chordRoot[k] = pick(p[kc1r + 2 * k], 12); h.chordType[k] = pick(p[kc1r + 2 * k + 1], kTypes); h.lane[k] = 1 + pick(p[kl1 + k], 8); }
        h.strumRate = pick(p[ksrate], 4); h.strumLen = pick(p[kslen], 17); h.pickRate = pick(p[kprate], 4); h.pickLen = pick(p[kplen], 17); h.moveRate = pick(p[kmrate], 4); h.moveLen = pick(p[kmlen], 17);
        for (int k = 0; k < 16; ++k)
        {
            h.steps[k] = (uint8_t)pick(p[ks01 + k], kStepKinds); h.accent[k] = p[ka01 + k] > 0.5f;
            uint8_t b = 0, m = 0;
            for (int i = 0; i < 6; ++i) { if (p[kn601 + 16 * i + k] > 0.5f) b |= (uint8_t)(1u << i); if (p[km101 + 16 * i + k] > 0.5f) m |= (uint8_t)(1u << i); }
            h.bits[k] = b; h.moves[k] = m;
        }
        h.feet = 0; for (int k = 0; k < 13; ++k) if (p[kf1 + k] > 0.5f) h.feet |= (uint16_t)(1u << k);
        h.swing = p[kswing] * 0.01f; h.speed = p[kspeed] * 0.01f; h.human = p[khuman] * 0.01f; h.upstroke = p[kupstroke] * 0.01f;
        h.velo = p[kvelo] * 0.01f; h.thumb = p[kthumb] * 0.01f; h.release = p[krelease] * 0.01f;
        h.pos = 0.028f * std::pow(9.0f, p[kpickpos] * 0.01f); h.edge = p[kedge] * 0.01f; h.scrape = p[kscrape] * 0.01f; h.chime = p[kchime] * 0.01f;
        h.vibrato = p[kvib] * 0.01f; h.vibRate = p[kvrate]; h.press = p[kpress] * 0.01f;
        h.glide = p[kglide] * 0.01f; h.scoop = p[kscoop] * 0.01f; h.block = p[kblock] * 0.01f; h.pedalTime = p[kptime] * 0.01f; h.path = p[kpath] * 0.01f;
        h.slant = p[kslant]; h.sweet = p[ksweet] * 0.01f; h.drift = p[kdrift] * 0.01f; h.snap = p[ksnap] * 0.01f; h.tune = p[ktune] * 0.01f;
        h.song = pick(p[ksong], 3); h.songBars = pick(p[kbars], 4); h.songLen = pick(p[ksonglen], 9);
        player_.set(h, strings_);
        feel_.set = pick(p[kstrings], kStringSets); feel_.bar = pick(p[kbarmat], kBars); feel_.sustain = p[ksustain] * 0.01f; feel_.age = p[kage] * 0.01f;
        feel_.buzz = p[kbuzz] * 0.01f; feel_.stiff = p[kstiff] * 0.01f; feel_.drone = p[kdrone] * 0.01f; feel_.couple = p[kcouple] * 0.01f;
        feel_.weight = p[kweight] * 0.01f; feel_.noise = p[knoise] * 0.01f;
        for (int k = 0; k < 8; ++k) if (tapped_[k]) { tapped_[k] = false; player_.tapChord(strings_, k); touched_[k] = true; if (h.by == kHandChord) put(kkeychord, (float)(h.chordType[k] + 1)); }
    }
    void midi(const mpc::MidiEvent& e)
    {
        if (e.isNoteOn()) player_.noteOn(strings_, e.note(), e.velocity());
        else if (e.isNoteOff()) player_.noteOff(strings_, e.note());
        else if (e.isPitchBend()) player_.bend(e.pitchBend() / 8192.0f);
        else if ((e.data[0] & 0xF0) == 0xD0) player_.pressure(e.data[1] / 127.0f);
        else if (e.isController())
        {
            if (e.controller() == 1) player_.wheel(e.controllerValue() / 127.0f);
            else if (e.controller() == 11) cc11_ = e.controllerValue() / 127.0f;
            else if (e.controller() == 64) player_.pedal(e.controllerValue() >= 64);
            else if (e.controller() == 120 || e.controller() == 123) player_.allOff(strings_);
            else if (e.controller() == 121) { player_.wheel(0); player_.bend(0); player_.pressure(0); cc11_ = 1; }
        }
    }
    // ---- the screen: values we changed first, then the pictures, at most eight a block -------------------------------------
    bool tell(int i, float v)
    {
        if (std::fabs(v - shownNow_[i]) < 1e-4f) return false;
        shownNow_[i] = v; set(i, v); notifyHostParameterChanged(i);
        return true;
    }
    void show(int frames)
    {
        using namespace gp;
        int sent = 0;
        while (queueN_ > 0 && sent < 8)
        {
            const int i = queue_[--queueN_];
            queued_[i] = false;
            notifyHostParameterChanged(i); ++sent;
        }
        const int lit = player_.playing() || strings_.count() > 0 || player_.sounded() ? player_.chordNow() : -1;
        for (int k = 0; k < 8; ++k)
        {
            const float want = lit == k ? 1.0f : 0.0f;
            if (p_[kp1 + k] != want || touched_[k]) { touched_[k] = false; put(kp1 + k, want); }
        }
        if (quiet_ > 0) { quiet_ -= frames; return; }
        if ((looks_ -= frames) > 0 || sent >= 8) return;
        looks_ = (int)(fs_ / 24);
        const Tuning& t = tuning(pick(p_[ktuning], kTunings));
        const float fret = clampf(player_.barNow(), 0, 24);
        if (tell(kbarx, std::floor(Player::placeOf(fret) * 600 + 0.5f) / 600)) ++sent;
        const uint16_t lamps = player_.buttonsNow(), chord = player_.chordStrings();
        const int zone = std::min(kZones - 1, (int)(fret / 3.4f));
        const int total = kShown - (kbarx + 1);
        const bool rings = strings_.count() > 0;
        for (int q = 0; q < total && sent < 8; ++q)
        {
            const int i = kbarx + 1 + (turn_ + q) % total;
            int v = 0;
            if (i <= kw12)
            {
                const float a = strings_.level(i - kw1);
                const int s = a < 0.004f ? 0 : std::min(kSwing - 1, 1 + (int)((kSwing - 1.5f) * std::sqrt(std::min(1.0f, a * 1.7f))));
                v = s ? zone * kSwing + s : 0;
            }
            else if (i <= ki12) v = chord >> (i - ki1) & 1 && rings;
            else if (i <= ko13) v = lamps >> (i - ko1) & 1;
            else if (i <= ku12) { const int s = i - ku1; v = s < t.n && strings_.level(s) > 0.004f ? mod12((int)std::lround(strings_.note(s))) : 12; }
            else if (i <= ke12) { const int s = i - ke1; v = s < t.n ? t.open[s] % 12 : 12; }
            else if (i <= kk13) v = t.card[p_[korder] > 0.5f && t.twoOrders ? swapped(i - kk1) : i - kk1];
            else if (i <= kr5) v = t.card[t.moves[i - kr1]];
            else if (i == kcount) v = t.n / 2 - 3;
            else if (i == klook) v = model(pick(p_[kguitar], kModels)).look;
            else if (i == ktilt) v = std::min(4, std::max(0, 2 + (int)std::lround(player_.slantNow() * 0.67f)));
            else if (i == kstepnow) v = player_.stepNow;
            else if (i == kmovenow) v = player_.moveNow;
            else if (i == ksongnow) v = player_.songNow;
            else if (i == kglow) v = glow();
            if (tell(i, (float)v)) ++sent;
        }
        turn_ = (turn_ + 7) % total;
    }
    static int swapped(int k) { return k == 0 ? 2 : k == 2 ? 0 : k == 8 ? 10 : k == 10 ? 8 : k; }

    std::atomic<bool> clear_{ true };
    Hands hands_;
    float last_[gp::Count] = {}, shownNow_[gp::Count] = {}, l_[kChunk] = {}, r_[kChunk] = {};
    bool queued_[gp::Count] = {}, tapped_[8] = {}, touched_[8] = {};
    int queue_[gp::Count] = {}, queueN_ = 0, key_ = 4, phase_ = 0, quiet_ = 0, looks_ = 0, turn_ = 0, fill_ = 0;
    float setOld_ = 1;
};

}  // namespace sz
