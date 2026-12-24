// GreasyCratez Steelz: steel guitars, from a hollow koa box to a universal twelve-string pedal steel. No samples.
//
// Signal flow:
//   keys, chord pads, a finger on the bar or on the strings, or the sequencers (PICK, MOVES, STRUM, SONG)
//     -> Player (src/sz_player.h) with Rig (src/sz_rig.h): a chord becomes a fret for the bar, pedals and knee levers, and strings
//     -> Strings (src/sz_strings.h): up to twelve waveguide strings that can change length while they ring, and the bar's noise
//     -> Pickup (src/sz_pickup.h) -> volume pedal and Swell -> Amp and Cab (src/gz_amp.h, from our Electricz)
//     -> or, for the acoustic ones, Body (src/sz_body.h): a hollow box or aluminium cones and two microphones; Body Blend mixes them
//     -> tremolo -> warmth, chorus, echo, reverb, Volume, soft limit (src/hz_fx.h, from our Harpz) -> out
//
// The parameter list lives in tools/panel.py (it writes src/gp_params.h); ids and order are permanent once released.
// Parameter 0 is Volume because the MPC nudges parameter 0 on every load. Those from "barx" on only drive the picture.
#include "sz_steel.h"
#include "sz_pickup.h"
#include "sz_body.h"
#include "gz_amp.h"
#include "hz_fx.h"
#include "gc_preset_report.h"

using namespace gp;

class Steelz : public sz::Steel
{
public:
    Steelz() : sz::Steel(info())
    {
        cabs_ = gz::cabBank(44100); bodies_ = sz::bodyBank(44100);
        for (auto& e : fx_.eb) e.assign(harp::Fx::EL, 0.0f);           // so that reset() in process() allocates nothing
    }
    void prepare(double rate, int block) override
    {
        cabs_.store(gz::cabBank(rate)); bodies_.store(sz::bodyBank(rate));       // built here, never in process()
        sz::Steel::prepare(rate, block);
    }

protected:
    static mpc::PluginInfo info()
    {
        mpc::PluginInfo i;
        i.name = "Steelz"; i.vendor = "GreasyCratez"; i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('S', 't', 'l', 'z');
        i.version = 1000;                                              // 0.1.0 = X*10000 + Y*1000 + Z*10
        i.numInputs = 0; i.numOutputs = 2; i.tailSamples = 441000;
        return i;
    }
    void begin(float fs) override
    {
        pickup_.prepare(fs); amp_.prepare(fs); cab_.prepare(fs, cabs_.load()); body_.prepare(fs, bodies_.load()); fx_.reset(fs);
        on_ = blend_ = -1; tick_ = 0; still_ = 0; swell_ = 1; vol_ = 1; seen_ = 0; tremPh_ = 0; cc11_ = 1;
    }
    void derive(const float* p, double bpm) override
    {
        pickup_.set(gz::pick(p[kpickup], sz::kPickups), p[kplace] * 0.01f, p[ktone] * 0.01f, p[klevel] * 0.01f);
        for (int i = 0; i < 12; ++i) pickup_.open(i, (float)player_.openNote(i));
        amps_.model = gz::pick(p[kamp], gz::kAmps);
        amps_.gain = p[kgain] * 0.01f; amps_.master = p[kmaster] * 0.01f; amps_.sag = p[ksag] * 0.01f;
        amps_.bass = p[kbass] * 0.01f; amps_.middle = p[kmiddle] * 0.01f; amps_.treble = p[ktreble] * 0.01f; amps_.presence = p[kpresence] * 0.01f;
        cset_.amp = amps_.model; cset_.cab = gz::pick(p[kcab], gz::kCabs); cset_.mic = p[kcabmic] * 0.01f; cset_.air = p[kair] * 0.01f; cset_.wild = p[kwild] * 0.01f; cset_.thump = 0.5f;
        bset_.body = gz::pick(p[kbody], sz::kBodies); bset_.size = p[ksize] * 0.01f; bset_.mic = p[kmic] * 0.01f; bset_.amount = 0.86f; bset_.ring = 0.5f; bset_.width = 1;
        ampWant_ = p[kampon] > 0.5f ? 1.0f : 0.0f; blendWant_ = p[kblend] * 0.01f;
        if (on_ < 0) { on_ = ampWant_; blend_ = blendWant_; }
        const float w = p[kswell] * 0.01f;
        swellFrom_ = 1 - w; swellRate_ = 1.0f / ((0.03f + 1.6f * p[kswellt] * p[kswellt] * 1e-4f) * fs_);
        const float foot = p[kfoot] * 0.01f * cc11_;
        foot_ = foot * foot;
        trem_ = p[ktrem] * 0.01f; tremInc_ = p[ktremr] / fs_;
        // effects
        harp::FxSet& f = fxs_;
        f.sr = fs_; f.warm = p[kwarm] * 0.01f; f.bassDb = p[klow]; f.trebleDb = p[khigh];
        f.cType = 2; f.cHz = 0.55f; f.cDepth = 0.55f; f.cMix = p[kchorus] * 0.01f;
        static const float beats[8] = { 0.25f, 1.0f / 3, 0.5f, 0.75f, 1, 1.5f, 0, 0 };
        const int et = gz::pick(p[ketime], 8);
        f.eSamples = et < 6 ? (float)(beats[et] * 60.0 / bpm) * fs_ : (et == 6 ? 0.112f : 0.260f) * fs_;
        f.eMix = p[kecho] * 0.01f; f.eFb = p[kerep] * 0.0088f; f.eTone = p[ketone] * 0.01f; f.eTape = true;
        f.rMix = p[kroom] * 0.01f; f.rSize = p[kroomsize] * 0.01f; f.rDamp = p[kdark] * 0.01f; f.air = p[klate] * 0.01f;
        f.width = p[kwidth] * 0.01f; f.volume = gz::dbGain(p[kvolume]);
    }
    void voice(float* l, float* r, int n) override
    {
        if (player_.strokes != seen_) { seen_ = player_.strokes; swell_ = swellFrom_; }        // the foot comes down as the picks strike
        if (strings_.count()) still_ = 0;
        else if (still_ < (int)(0.6f * fs_)) still_ += n;              // nothing rings and the box has died away: rest
        else { for (int i = 0; i < n; ++i) l[i] = r[i] = 0; return; }
        for (int i = 0; i < n; ++i)
        {
            if (tick_-- <= 0) { tick_ = 31; amp_.set(amps_); cab_.set(cset_); body_.set(bset_); }
            if (strings_.count()) strings_.run();
            const float hiss = strings_.barNoise();
            swell_ = std::min(1.0f, swell_ + swellRate_);
            const float want = foot_ * swell_ * swell_;
            vol_ += (want < vol_ ? 0.012f : 0.006f) * (want - vol_);
            on_ += 0.002f * (ampWant_ - on_); blend_ += 0.002f * (blendWant_ - blend_);
            float a = 0, b = 0;
            if (blend_ < 0.999f)
            {
                const float x = (pickup_.run(strings_) + hiss) * vol_;
                a = b = x;
                if (on_ > 0.001f)
                {
                    a = b = amp_.run(x);
                    cab_.run(a, b, false);
                    if (on_ < 0.999f) { a = gz::mix(x, a, on_); b = gz::mix(x, b, on_); }
                }
            }
            if (blend_ > 0.001f)
            {
                float s = 0, c, d;
                for (int q = 0; q < strings_.count(); ++q) s += strings_.out(strings_.index(q));
                body_.run((s * 0.5f + hiss * 1.4f) * vol_, c, d);
                a = gz::mix(a, c * 0.8f, blend_); b = gz::mix(b, d * 0.8f, blend_);
            }
            l[i] = a; r[i] = b;
        }
    }
    void after(float* l, float* r, int n) override
    {
        if (trem_ > 0.003f || tremNow_ > 0.003f)
            for (int i = 0; i < n; ++i)
            {
                tremNow_ += 0.001f * (trem_ - tremNow_);
                tremPh_ += tremInc_; if (tremPh_ >= 1) tremPh_ -= 1;
                const float t = tremPh_ < 0.5f ? 4 * tremPh_ - 1 : 3 - 4 * tremPh_, g = 1 - tremNow_ * 0.45f * (1 + t * (1.5f - 0.5f * t * t));
                l[i] *= g; r[i] *= g;
            }
        fx_.process(fxs_, l, r, n, strings_.count() > 0);
    }
    void flush() override { cab_.flush(); pickup_.flush(); body_.flush(); }
    int glow() override { return on_ > 0.5f && blend_ < 0.9f ? std::min(7, 1 + (int)(amp_.supply() * 9)) : 0; }

private:
    sz::Pickup pickup_;
    gz::Amp amp_;
    gz::Cab cab_;
    gz::AmpSet amps_;
    gz::CabSet cset_;
    sz::Body body_;
    sz::BodySet bset_;
    harp::Fx fx_;
    harp::FxSet fxs_;
    std::atomic<const gz::CabBank*> cabs_{ nullptr };
    std::atomic<const sz::BodyBank*> bodies_{ nullptr };
    float on_ = -1, ampWant_ = 1, blend_ = -1, blendWant_ = 0, swell_ = 1, swellFrom_ = 1, swellRate_ = 0, foot_ = 1, vol_ = 1, trem_ = 0, tremNow_ = 0, tremInc_ = 0, tremPh_ = 0;
    int tick_ = 0, still_ = 0, seen_ = 0;
};
GC_PLUGIN_ENTRY(Steelz)
