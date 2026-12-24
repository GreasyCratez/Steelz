// sz_player.h - the two hands, two feet and two knees of Steelz.
//
//   keys / pads / the screen -> a chord -> Rig (sz_rig.h): a fret, pedals, strings -> the bar slides there, the pedals pull
//   strum sequencer (sweep, back, chop, bass, pinch), picking sequencer (six strings x sixteen steps), moves sequencer (five pedals
//   and a dip of the bar x sixteen steps), song lane (which of the eight chords, bar by bar) -> single plucks -> Strings
//   The KEYS buttons say what a key is: one of sixteen pads (it starts the sequencers), or played by hand: a chord on this key,
//   one string of the guitar (and the pedals, in the bass), or simply its own note.
//
// Every string's pitch is worked out here, sixteen samples at a time: open string + pedals + bar + what a finger bends.
// Shaped after the player of our own guitars (gz_player.h, Acousticz and Electricz).
//
// SPDX-License-Identifier: MIT
#pragma once

#include "sz_rig.h"
#include "sz_strings.h"

namespace sz {

// ---- patterns ------------------------------------------------------------------------------------------------------------
enum Step { kRest, kSweep, kBack, kChop, kBass, kPinch, kStepKinds };
struct Strum { const char* name; const char* s; };                     // sixteen sixteenths; capitals are accents
constexpr int kStrums = 20;
inline const Strum& strumPattern(int i)
{
    static const Strum p[kStrums] = {
        { "Long Notes", "P..............." },    { "Half Notes", "P.......p......." },    { "Ballad", "D.......p...u..." },
        { "Two Step", "B...P...B...P..." },      { "Boom Chop", "B...X...B...X..." },     { "Back Beat", "....P.......P..." },
        { "Chop", "....X.......X..." },          { "Western Swing", "P..X..p.X..P..X." }, { "Shuffle Stab", "P..p....P..p...." },
        { "Hula", "D...d.u.D...d.u." },          { "Slack Key", "B..d..u.B..d.du." },     { "Off Beat", "..P...P...P...P." },
        { "Charleston", "P.....P........." },    { "Push", "D.....D...D....." },          { "Eighths", "D.d.D.d.D.d.D.d." },
        { "Sixteenths", "PpppPpppPpppPppp" },    { "Answer", "........D..u..p." },        { "Testify", "D.uDx.Dud.uDxuDu" },
        { "Train", "B.xuB.xuB.xuB.xu" },         { "Slow Roll", "D...u...d...u..." },
    };
    return p[i < 0 ? 0 : i >= kStrums ? kStrums - 1 : i];
}
inline int stepKind(char c)
{
    switch (c | 32) { case 'd': return kSweep; case 'u': return kBack; case 'x': return kChop; case 'b': return kBass; case 'p': return kPinch; default: return kRest; }
}
inline bool stepAccent(char c) { return c >= 'A' && c <= 'Z'; }

struct Picking { const char* name; const char* s; };                   // 6 = the lowest string of the chord .. 1 = the highest; "." = nothing
constexpr int kPickings = 16;
inline const Picking& picking(int i)
{
    static const Picking p[kPickings] = {
        { "Forward Roll", "4 3 2 4 3 2 4 3 2 4 3 2 4 3 2 1" },     { "Rise And Fall", "6 . 4 . 3 . 2 . 1 . 2 . 3 . 4 ." },
        { "Slow Climb", "6 . . . 4 . . . 3 . . . 2 . . ." },       { "Ballad", "6 . 3 . 2 . 3 . 1 . 3 . 2 . 3 ." },
        { "Thumb And Grip", "6 . . . 321 . . . 5 . . . 321 . . ." }, { "Sixths", "42 . . . 31 . . . 42 . . . 53 . . ." },
        { "Banjo", "3 2 1 3 2 1 3 2 1 3 2 1 3 1 2 1" },            { "Square Roll", "4 3 1 2 4 3 1 2 4 3 1 2 4 3 1 2" },
        { "Waterfall", "1 2 3 4 5 6 . . 1 2 3 4 5 6 . ." },        { "Island Night", "6 . . 32 . . 1 . 5 . . 32 . . 1 ." },
        { "Sparse", "6 . . . . . 2 . . . 1 . . . 3 ." },           { "Three Three 2", "6 . . 321 . . 32 . 5 . . 321 . . 21 ." },
        { "Stairs", "6 5 4 3 5 4 3 2 4 3 2 1 3 2 1 2" },           { "Harp", "6 5 4 3 2 1 2 3 4 5 4 3 2 1 2 3" },
        { "Top Line", "1 . . . 2 . . 1 . . 3 . 2 . . ." },         { "Tremolo", "21 21 21 21 21 21 21 21 32 32 32 32 32 32 32 32" },
    };
    return p[i < 0 ? 0 : i >= kPickings ? kPickings - 1 : i];
}
inline void tokens(const char* s, uint8_t out[16], int top)            // bit 0 = the lowest row
{
    for (int k = 0; k < 16; ++k)
    {
        out[k] = 0;
        while (*s == ' ') ++s;
        for (; *s && *s != ' '; ++s) if (*s >= '1' && *s < '1' + top) out[k] |= (uint8_t)(1u << (top - 1 - (*s - '1')));
    }
}
inline void pickingBits(int i, uint8_t out[16]) { tokens(picking(i).s, out, 6); }

struct Moves { const char* name; const char* s; };                     // which of the five changes is down (1..5), 6 = the bar dips
constexpr int kMoves = 14;
inline const Moves& movement(int i)
{
    static const Moves p[kMoves] = {
        { "None", ". . . . . . . . . . . . . . . ." },             { "Press And Lift", ". . . . 12 12 12 12 12 12 12 12 . . . ." },
        { "Late Lift", "12 12 12 12 12 12 12 12 12 12 12 12 . . . ." }, { "Resolve", "2 2 2 2 2 2 2 2 . . . . . . . ." },
        { "First Only", ". . 1 1 1 1 1 1 . . 1 1 1 1 1 1" },       { "See Saw", ". . . . 1 1 1 1 . . . . 2 2 2 2" },
        { "Knee", ". . . . . . . . 3 3 3 3 3 3 . ." },             { "Sigh", ". . . . . . . . . . . . 4 4 4 4" },
        { "Cry", ". . 12 12 1 1 . . . . 12 12 1 1 . ." },          { "Walk", ". . . . 1 1 1 1 12 12 12 12 3 3 3 3" },
        { "Dips", ". . . 6 . . . . . . . 6 . . . ." },             { "Slow Wave", "1 1 1 1 1 1 1 1 5 5 5 5 5 5 5 5" },
        { "Flutter", "1 . 1 . 1 . 1 . 2 . 2 . 2 . 2 ." },          { "Everything", ". 6 1 1 12 12 2 2 . . 3 3 4 4 5 5" },
    };
    return p[i < 0 ? 0 : i >= kMoves ? kMoves - 1 : i];
}
inline void moveBits(int i, uint8_t out[16])                           // bit 0..4 the changes, bit 5 the dip
{
    uint8_t b[16]; tokens(movement(i).s, b, 6);
    for (int k = 0; k < 16; ++k) { out[k] = 0; for (int r = 0; r < 6; ++r) if (b[k] >> (5 - r) & 1) out[k] |= (uint8_t)(1u << r); }
}

struct Song { const char* name; int chord[8][2]; int lane[8]; int len; };   // semitones above the key, chord type; the lane plays 1..8
constexpr int kSongs = 18;
inline const Song& song(int i)
{
    static const Song s[kSongs] = {
        { "I IV V I", {{0,0},{5,0},{7,0},{7,2},{2,1},{9,1},{0,2},{5,9}}, {1,2,3,1,1,2,3,1}, 4 },
        { "I V vi IV", {{0,0},{7,0},{9,1},{5,0},{2,1},{4,1},{0,7},{7,6}}, {1,2,3,4,1,2,3,4}, 4 },
        { "Honky Tonk", {{0,0},{5,0},{7,2},{0,2},{2,2},{7,0},{9,1},{5,9}}, {1,1,2,1,1,5,3,3}, 8 },
        { "Teardrop", {{0,0},{9,1},{5,0},{7,2},{5,1},{0,7},{2,4},{4,4}}, {1,2,3,4,1,2,5,4}, 8 },
        { "Long Highway", {{0,0},{4,2},{9,1},{5,0},{7,0},{2,1},{0,7},{10,0}}, {1,2,3,4,1,5,1,5}, 8 },
        { "Island Vamp", {{0,9},{2,2},{7,2},{0,2},{5,9},{5,1},{9,2},{7,10}}, {1,1,2,3,1,1,2,3}, 8 },
        { "Moonlight", {{0,3},{5,1},{0,9},{7,10},{9,2},{2,10},{4,4},{5,3}}, {1,2,1,5,6,4,3,4}, 8 },
        { "Western Swing", {{0,9},{0,2},{5,9},{6,12},{0,9},{9,2},{2,10},{7,10}}, {1,2,3,4,5,6,7,8}, 8 },
        { "ii V I", {{2,4},{7,10},{0,3},{9,10},{5,3},{4,4},{0,9},{7,15}}, {1,2,3,4,1,2,3,3}, 8 },
        { "Blues", {{0,2},{5,2},{7,2},{0,10},{5,10},{7,10},{0,9},{10,2}}, {1,2,1,1,2,1,3,1}, 8 },
        { "Praise", {{0,0},{5,0},{7,2},{0,2},{9,1},{4,1},{10,0},{5,1}}, {1,4,2,8,1,3,1,3}, 8 },
        { "Minor Trail", {{0,1},{8,0},{3,0},{10,0},{5,1},{7,2},{0,8},{7,1}}, {1,2,3,4,1,2,5,6}, 8 },
        { "Canyon", {{0,5},{10,0},{5,7},{0,7},{3,0},{8,3},{0,11},{7,6}}, {1,2,3,4,1,2,3,4}, 4 },
        { "Drift", {{0,3},{3,3},{8,3},{1,3},{5,7},{10,7},{0,5},{7,6}}, {1,2,3,4,1,2,3,4}, 4 },
        { "Lo-Fi Loop", {{5,3},{4,4},{2,4},{0,3},{9,4},{7,10},{5,8},{0,7}}, {1,2,3,4,1,2,3,5}, 8 },
        { "Andalusia", {{0,1},{10,0},{8,0},{7,0},{5,1},{3,0},{7,2},{0,1}}, {1,2,3,4,1,2,3,4}, 4 },
        { "Slow Orbit", {{0,3},{7,4},{5,3},{0,7},{9,4},{4,4},{5,8},{10,3}}, {1,2,3,4,5,6,7,8}, 8 },
        { "One Chord", {{0,0},{0,9},{0,7},{0,6},{0,2},{0,5},{0,3},{0,11}}, {1,1,1,1,1,1,1,1}, 1 },
    };
    return s[i < 0 ? 0 : i >= kSongs ? kSongs - 1 : i];
}

// ---- the player ------------------------------------------------------------------------------------------------------------
enum Play { kPlayStrum, kPlayPattern, kPlayPicking, kPlayNotes, kPlayLead, kPlays };
enum Keys { kKeysPads, kKeysScale, kKeysHeld, kKeyModes };
enum ByHand { kHandPads, kHandChord, kHandStrings, kHandNotes, kHandModes };

struct Hands
{
    int play = 1, keys = 0, key = 0, scale = 0, tuning = 0, octave = 0, voicing = kGrip, position = 0;
    int by = kHandPads, set = 1;                                       // set: the chord every key plays, 0 = the scale's own, else its type + 1
    bool hold = false, full = true, day = false;
    int chordRoot[8] = {}, chordType[8] = {};
    int strumRate = 1, strumLen = 16, pickRate = 1, pickLen = 16, moveRate = 1, moveLen = 16;
    uint8_t steps[16] = {}, bits[16] = {}, moves[16] = {};
    bool accent[16] = {};
    uint16_t feet = 0;                                                 // pedals and levers held down on the screen
    float swing = 0, speed = 0.4f, human = 0.2f, upstroke = 0.6f, velo = 0.7f, thumb = 0.5f, release = 0.3f;
    float pos = 0.2f, edge = 0.6f, scrape = 0.4f, vibrato = 0, vibRate = 5.2f, bendRange = 2;
    float glide = 0.35f, scoop = 0, block = 0.3f, pedalTime = 0.3f, path = 0.5f, slant = 0, sweet = 0.5f, drift = 0.2f, snap = 0.8f, chime = 0, press = 0, tune = 0;
    int song = 0, songBars = 1, songLen = 4, lane[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
};
struct Clock { bool playing = false, ppq = false; double bpm = 120, pos = 0; };

struct Ramp                                                            // from here to there with a soft start and a soft landing
{
    float a = 0, b = 0, now = 0, u = 1, du = 1;
    void jump(float v) { a = b = now = v; u = 1; }
    void go(float to, float seconds, float fs, int tick) { a = now; b = to; u = 0; du = (float)tick / (std::max(0.0005f, seconds) * fs); }
    void tick()
    {
        if (u >= 1) return;
        u += du;
        if (u >= 1) { u = 1; now = b; return; }
        now = a + (b - a) * u * u * (3 - 2 * u);
    }
};

class Player
{
public:
    static constexpr int kTick = 16;
    // the drawn neck (tools/sz_geom.py): the touch area starts 40 pixels before the nut, the strings are 742 long to the bridge
    static constexpr float kTouchW = 596, kBefore = 40, kScale = 742;
    static float fretAt(float x) { const float d = x * kTouchW - kBefore; return d <= 0 ? 0 : std::min(24.0f, -12 * std::log2(1 - std::min(d, 700.0f) / kScale)); }
    static float placeOf(float fret) { return fret <= 0.02f ? 0.018f : clampf((kBefore + kScale * (1 - std::exp2(-fret / 12))) / kTouchW, 0, 1); }

    int strokes = 0;                                                   // counts up with every stroke: the volume pedal listens

    void prepare(float fs) { fs_ = fs; built_ = -1; reset(); }
    void reset()
    {
        for (auto& p : pend_) p.left = -1;
        std::memset(held_, 0, sizeof held_); numHeld_ = 0;
        cur_ = -1; root_ = -1; gate_ = false; screen_ = 0; latched_ = false; running_ = false; heldWait_ = -1; phase_ = 0; stepNow = songNow = moveNow = 0;
        for (int i = 0; i < 12; ++i) { owner_[i] = -1; x_[i].jump(0); p_[i].jump(0); wob_[i] = 0; }
        keyed_ = -1; pedal_ = letGo_ = lift_ = manual_ = false; keyFeet_ = 0; workFeet_ = 0; dipOn_ = false;
        lastStep_ = lastSong_ = lastMove_ = INT64_MIN; beat_ = 0; bend_ = wheel_ = bendSm_ = 0; plateQuiet_ = barQuiet_ = 1 << 20; plate_ = -1; auto_ = false;
        bar_.jump((float)std::max(3, h_.position)); scoop_ = err_ = dip_ = settle_ = 0; barOld_ = bar_.now; at_ = Hold(); buttons_ = 0; strokes = 0;
    }
    void set(const Hands& h, Strings& st)
    {
        const bool tuned = h.tuning != built_ || h.octave != h_.octave;
        const bool shape = tuned || h.voicing != h_.voicing || h.position != h_.position || h.path != h_.path || h.full != h_.full;
        const bool other = h.by != h_.by;
        h_ = h;
        if (tuned)
        {
            built_ = h.tuning; rig_.build(h.tuning);
            for (int i = 0; i < 12; ++i) { st.build(i, (float)openNote(i)); if (i >= strings()) st.damp(i, 0.03f); x_[i].jump(0); p_[i].jump(0); owner_[i] = -1; }
            at_ = Hold(); at_.n = strings(); buttons_ = 0; manual_ = false;
        }
        if (h_.by != kHandPads)                                        // played by hand: no sequencer, no song
        {
            h_.song = 0;
            h_.play = h_.by == kHandNotes ? (h.play == kPlayLead ? kPlayLead : kPlayNotes) : kPlayStrum;
        }
        if (other) letGo_ = true;
        if (h_.play >= kPlayNotes || manual_) return;
        if (keyed_ >= 0 && shape) chord(st, cur_, root_, type_, keyed_);
        else if (cur_ >= 0 && cur_ < 8 && (h.chordRoot[cur_] != root_ || h.chordType[cur_] != type_)) chord(st, cur_, h.chordRoot[cur_], h.chordType[cur_]);
        else if (shape && root_ >= 0) chord(st, cur_, root_, type_);
    }
    void clock(const Clock& c) { c_ = c; blockPos_ = 0; }
    int strings() const { return rig_.now().n; }

    // ---- input -------------------------------------------------------------------------------------------------------------
    void noteOn(Strings& st, int note, int vel)
    {
        const float v = velocity(vel);
        if (letGo_) letGo(st);
        if (h_.play >= kPlayNotes) { single(st, note, v); return; }
        if (h_.by == kHandChord)
        {
            press(note); latched_ = false; vel_ = v;
            chord(st, 8, note % 12, h_.set > 0 ? h_.set - 1 : inScale(note % 12), note);
            stroke(kSweep, v);
            return;
        }
        if (h_.by == kHandStrings) { pickKey(st, note, v); return; }
        if (h_.keys == kKeysPads)
        {
            const int k = (((note - 36) % 16) + 16) % 16;
            if (k >= 8)                                                // the upper pads are single strokes, and the first two pedals
            {
                if (root_ < 0 && !manual_) chord(st, 0, h_.chordRoot[0], h_.chordType[0]);
                if (k < 14) { static const int s[6] = { kSweep, kBack, kChop, kBass, kPinch, kPinch }; harm_ = k == 13; stroke(s[k - 8], v); harm_ = false; }
                else { keyFeet_ |= (uint16_t)(1u << rig_.now().moves[k - 14]); footKey_[k - 14] = note; }
                return;
            }
            press(note);
            begin(st, k, h_.chordRoot[k], h_.chordType[k], v);
        }
        else if (h_.keys == kKeysScale) { press(note); begin(st, 8, note % 12, inScale(note % 12), v); }
        else { press(note); heldWait_ = (int)(0.014f * fs_); heldVel_ = v; }
    }
    void noteOff(Strings& st, int note)
    {
        for (int k = 0; k < 2; ++k) if (footKey_[k] == note) { footKey_[k] = -1; keyFeet_ &= (uint16_t)~(1u << rig_.now().moves[k]); }
        if (h_.by == kHandStrings && pedalKey(note) >= 0) { keyFeet_ &= (uint16_t)~(1u << pedalKey(note)); return; }
        if (h_.play >= kPlayNotes || h_.by == kHandStrings)
        {
            for (int i = 0; i < strings(); ++i) if (owner_[i] == note)
            {
                owner_[i] = -1;
                if (h_.play == kPlayLead)                              // back to a key still held
                {
                    int best = -1; uint32_t when = 0;
                    for (int k = 0; k < 128; ++k) if (held_[k] && k != note && order_[k] >= when) { best = k; when = order_[k]; }
                    if (best >= 0) { legato(st, i, best, note); release(note); return; }
                }
                if (!h_.hold && !pedal_) { st.damp(i, releaseTime()); for (auto& p : pend_) if (p.string == i) p.off = true; }
            }
            release(note);
            return;
        }
        if (held_[note]) release(note);
    }
    void allOff(Strings& st)
    {
        std::memset(held_, 0, sizeof held_); numHeld_ = 0; latched_ = false; screen_ = 0; keyFeet_ = 0; footKey_[0] = footKey_[1] = -1;
        for (int i = 0; i < 12; ++i) { st.damp(i, 0.08f); owner_[i] = -1; }
        for (auto& p : pend_) p.left = -1;
        running_ = false; gate_ = false; pedal_ = false;
    }
    void pedal(bool down)
    {
        if (h_.by == kHandPads) { pedal_ = false; return; }
        if (pedal_ && !down) lift_ = true;
        pedal_ = down;
    }
    void pressure(float p) { press_ = p; }
    void tapChord(Strings& st, int k)                                  // a chord pad on the screen
    {
        if (h_.play == kPlayPattern || h_.play == kPlayPicking)
        {
            if (screen_ == k + 1) { screen_ = 0; return; }
            screen_ = k + 1;
        }
        begin(st, k, h_.chordRoot[k], h_.chordType[k], 0.8f);
    }
    void bend(float b) { bend_ = b; }
    void wheel(float w) { wheel_ = w; }
    // a finger on the drawn strings: y 0 = below the string nearest you .. 1 = beyond the furthest, x 0 = towards the neck .. 1 = at the bridge
    void finger(Strings& st, float y, float x, bool silent)
    {
        const int n = strings(), cell = std::min(n - 1, std::max(0, (int)(y * n)));
        const float pos = mix(0.30f, 0.035f, x), reach = n / 6.0f;
        if (silent || plate_ < 0) { if (!silent && plate_ < 0) touch(st, cell, 0.75f, pos); plate_ = cell; plateY_ = y; plateQuiet_ = silent ? 1 << 20 : 0; return; }
        const int jump = std::abs(cell - plate_);
        const bool fresh = std::fabs(y - plateY_) > 0.5f || (plateQuiet_ > (int)(0.08f * fs_) && jump >= 3 * reach) || (plateQuiet_ > (int)(0.15f * fs_) && jump >= 2);
        const float v = clampf(0.5f + 5.0f * std::fabs(y - plateY_), 0.4f, 1.0f);
        if (fresh || (cell == plate_ && plateQuiet_ > (int)(0.25f * fs_))) touch(st, cell, 0.75f, pos);
        else for (int c = plate_; c != cell;) { c += cell > plate_ ? 1 : -1; touch(st, c, v, pos, std::abs(c - plate_) * 0.003f); }
        plate_ = cell; plateY_ = y; plateQuiet_ = 0;
    }
    // a finger on the neck takes the bar away from the chords: x along the neck, y: the upper half shakes it
    void slide(Strings& st, float x, float y, bool silent)
    {
        if (silent) return;
        const float f = fretAt(x);
        const bool close = barQuiet_ < (int)(0.25f * fs_) || std::fabs(f - bar_.now) < 1.5f;
        if (!manual_)
        {
            manual_ = true; keyed_ = -1; root_ = -1; cur_ = -1; screen_ = 0; latched_ = false;
            at_ = rig_.free((int)(f + 0.5f), 0);
            for (int i = 0; i < strings(); ++i) { x_[i].go(0, 0.06f, fs_, kTick); st.free(i); }
        }
        bar_.go(f, close ? 0.022f : 0.03f + travel(f) * 0.6f, fs_, kTick);
        barTouch_ = f; barQuiet_ = 0; shake_ = clampf((y - 0.55f) * 2.2f, 0, 1);
    }

    // ---- every kTick samples ---------------------------------------------------------------------------------------------------
    void tick(Strings& st)
    {
        if (plateQuiet_ < (1 << 20)) plateQuiet_ += kTick;
        if (barQuiet_ < (1 << 20))
        {
            const int was = barQuiet_; barQuiet_ += kTick;
            const int rest = (int)(0.07f * fs_);
            if (manual_ && was < rest && barQuiet_ >= rest) bar_.go(mix(barTouch_, std::floor(barTouch_ + 0.5f), h_.snap), 0.05f, fs_, kTick);   // the ear finds the fret
        }
        if (heldWait_ > 0 && (heldWait_ -= kTick) <= 0) { heldWait_ = -1; recognise(st); }
        if (letGo_) letGo(st);
        if (lift_)
        {
            lift_ = false;
            if (!h_.hold) { latched_ = false; if (h_.play >= kPlayNotes || h_.by == kHandStrings) for (int i = 0; i < strings(); ++i) if (owner_[i] < 0) st.damp(i, releaseTime()); }
        }
        const bool was = gate_;
        auto_ = h_.song == 2 && c_.playing && h_.play < kPlayNotes;
        const bool keys = numHeld_ > 0 || latched_ || screen_ > 0;
        gate_ = (keys && h_.play < kPlayNotes && h_.by != kHandStrings) || auto_;
        if (was && !gate_)
        {
            running_ = false; stepNow = songNow = moveNow = 0; workFeet_ = 0; dipOn_ = false;
            for (int i = 0; i < strings(); ++i) st.damp(i, releaseTime());
            for (auto& p : pend_) { if (h_.by == kHandPads) p.left = -1; else p.off = true; }
        }
        const double bpm = c_.bpm;
        const bool lock = c_.playing && c_.ppq;
        if (gate_)
        {
            if (lock) { beat_ = c_.pos + blockPos_ * bpm / (60.0 * fs_); if (!running_ || !locked_) begun(true); }
            else if (!running_ || locked_) { beat_ = 0; begun(false); }
            advance(st);
            if (!lock) beat_ += kTick * bpm / (60.0 * fs_);
        }
        blockPos_ += kTick;
        for (auto& p : pend_)
            if (p.left >= 0 && (p.left -= kTick) < 0) sound(st, p);
        pitches(st);
    }
    int stepNow = 0, songNow = 0, moveNow = 0;                         // for the picture: 1.., 0 = not running
    int chordNow() const { return !manual_ && (gate_ || root_ >= 0) ? cur_ : -1; }
    uint16_t buttonsNow() const { return order(buttons_); }
    uint16_t chordStrings() const { return at_.chord; }
    float barNow() const { return bar_.now + bendSm_ * h_.bendRange + scoop_ - dip_; }
    float slantNow() const { return h_.slant; }
    bool manual() const { return manual_; }
    bool playing() const { return gate_; }
    bool sounded() const { return numHeld_ > 0; }
    int openNote(int s) const { const Tuning& t = rig_.now(); return (s < t.n ? t.open[s] : t.open[t.n - 1]) + 12 * h_.octave; }
    const Rig& rig() const { return rig_; }
    const Hold& hold() const { return at_; }

private:
    struct Pend { int left = -1; int string = 0; float vel = 0, pos = 0, mute = 0, chime = 0; bool off = false; };

    float velocity(int v) const { return clampf(mix(0.8f, v / 127.0f, h_.velo), 0.05f, 1.0f); }
    float releaseTime() const { return 0.05f * std::pow(200.0f, h_.release); }
    float travel(float to) const                                       // how long the bar takes to get there
    {
        const float d = std::fabs(to - bar_.now);
        return 0.012f + 0.95f * h_.glide * h_.glide * (0.4f + 0.6f * std::min(1.0f, d / 7.0f));
    }
    float footTime() const { return 0.015f + 0.60f * h_.pedalTime * h_.pedalTime; }
    // the first three pedals and the levers for the E strings come in two orders; the table has one of them
    uint16_t order(uint16_t b) const
    {
        if (!h_.day || !rig_.now().twoOrders) return b;
        const auto swap = [&b](int p, int q) { const uint16_t x = (b >> p ^ b >> q) & 1; b ^= (uint16_t)(x << p | x << q); };
        swap(0, 2); swap(8, 10);
        return b;
    }
    void press(int note)
    {
        if (!held_[note]) { held_[note] = true; ++numHeld_; }
        order_[note] = ++stamp_;
        screen_ = 0;
    }
    void release(int note) { if (held_[note]) { held_[note] = false; if (--numHeld_ == 0 && (h_.hold || pedal_) && h_.play < kPlayNotes) latched_ = true; } }
    void letGo(Strings& st)
    {
        letGo_ = false;
        std::memset(held_, 0, sizeof held_); numHeld_ = 0; latched_ = pedal_ = lift_ = gate_ = running_ = false; screen_ = 0; heldWait_ = -1; stepNow = songNow = moveNow = 0;
        keyFeet_ = workFeet_ = 0; dipOn_ = false; footKey_[0] = footKey_[1] = -1;
        if (keyed_ >= 0) { keyed_ = root_ = cur_ = -1; }
        for (auto& p : pend_) p.left = -1;
        for (int i = 0; i < 12; ++i) { owner_[i] = -1; st.damp(i, 0.12f); }
    }
    // STRINGS: from C3 up one string on each key, as they lie on the guitar, the one nearest you first; an octave higher the
    // same strings as chimes, then stopped short. In the bass the left foot and the knees: C2 up the pedals, G#2 up the levers.
    int pedalKey(int note) const
    {
        const int k = note - 36;
        const int b = k >= 0 && k < 12 ? k : k == -1 ? 12 : -1;
        return b >= 0 && (rig_.now().has >> table(b) & 1) ? table(b) : -1;
    }
    int table(int b) const { const uint16_t m = order((uint16_t)(1u << b)); int k = 0; while (!(m >> k & 1)) ++k; return k; }
    void pickKey(Strings& st, int note, float v)
    {
        if (root_ < 0 && !manual_) chord(st, 0, h_.chordRoot[0], h_.chordType[0]);
        if (note < 48)
        {
            const int b = pedalKey(note);
            if (b >= 0) { keyFeet_ |= (uint16_t)(1u << b); return; }
        }
        press(note); vel_ = v;
        const int k = note < 48 ? ((note % 12) * strings()) / 12 : (note - 48) % 12, oct = note < 48 ? 0 : (note - 48) / 12;
        const int s = strings() <= k ? k - strings() : k;              // fewer strings than keys: they begin again
        owner_[s] = note;
        later(s, v, 0, oct == 2 ? 1.0f : 0, -1, oct == 1 || oct >= 3 ? 1.0f : 0);
        ++strokes;
    }
    int inScale(int pc) const
    {
        static const int types[4][12] = {
            { 0,0,1,0,1,0,0,0,0,1,0,12 }, { 1,0,12,0,0,1,0,1,0,0,0,0 }, { 1,0,1,0,0,0,0,1,0,12,0,0 }, { 0,0,1,0,12,0,0,1,0,1,0,0 } };
        return types[std::min(3, std::max(0, h_.scale))][mod12(pc - h_.key)];
    }
    void begin(Strings& st, int slot, int root, int type, float v)
    {
        if (h_.hold && latched_ && slot == cur_ && slot < 8 && numHeld_ == 1 && (h_.play == kPlayPattern || h_.play == kPlayPicking)) { latched_ = false; return; }
        latched_ = false;
        chord(st, slot, root, type);
        vel_ = v;
        if (h_.play != kPlayPattern && h_.play != kPlayPicking) stroke(kSweep, v);
    }
    static float cents(int tone, float sweet)                          // where the ear wants the thirds and sevenths of a still chord
    {
        return tone == 4 ? -0.12f * sweet : tone == 3 ? 0.10f * sweet : tone == 9 ? -0.10f * sweet : tone == 10 ? -0.06f * sweet : tone == 11 ? -0.08f * sweet : 0;
    }
    void chord(Strings& st, int slot, int root, int type, int key = -1)
    {
        root_ = mod12(root); type_ = type; cur_ = slot; keyed_ = key; manual_ = false; shake_ = 0;
        Ask q;
        q.root = root_; q.type = type; q.voicing = h_.voicing; q.path = h_.path; q.full = h_.full; q.close = (int)(bar_.b + 0.5f); q.low = h_.position; q.bass = -1;
        if (key >= 0) { int b = key - 12 * h_.octave; while (b < 40) b += 12; while (b > 76) b -= 12; q.bass = b; q.close = std::max(q.low, 5); }
        at_ = rig_.find(q);
        bool ringing = false;
        for (int i = 0; i < strings(); ++i)
        {
            const bool in = at_.chord >> i & 1;
            const int tone = mod12(rig_.now().open[i] + rig_.offset(i, at_.buttons) + at_.fret + at_.extra[i] - root_);
            const float x = in ? at_.extra[i] + cents(tone, h_.sweet) : 0;
            const float loud = st.level(i);
            if (loud > 0.01f && in && h_.block < 0.65f) { ringing = true; x_[i].go(x, travel((float)at_.fret), fs_, kTick); }
            else { x_[i].jump(x); if (loud > 0) st.damp(i, mix(0.16f, 0.035f, h_.block)); }
        }
        const float to = (float)at_.fret;
        if (ringing || h_.block < 0.65f)                               // the bar stays down: the way there is heard
        {
            if (h_.block > 0) bar_.now = mix(bar_.now, to, h_.block * h_.block);
            if (!ringing) bar_.now = to + clampf(bar_.now - to, -10 * h_.glide, 10 * h_.glide);
            bar_.go(to, travel(to), fs_, kTick);
        }
        else bar_.jump(to);
        err_ = 0.35f * h_.drift * h_.drift * rng_.bi(); settle_ = 0;
        bassTurn_ = 0;
    }
    void recognise(Strings& st)                                        // the notes held down, read as a chord
    {
        uint16_t pcs = 0; int low = -1, n = 0;
        for (int i = 0; i < 128; ++i) if (held_[i]) { if (low < 0) low = i; pcs |= (uint16_t)(1u << (i % 12)); ++n; }
        if (n == 0) return;
        int bestR = low % 12, bestT = n == 1 ? inScale(low % 12) : 0, best = -99;
        if (n > 1)
            for (int r = 0; r < 12; ++r)
                for (int t = 0; t < kTypes; ++t)
                {
                    const uint16_t m = typeTones(t), at = (uint16_t)(((m << r) | (m >> (12 - r))) & 0xFFF);
                    int s = 0;
                    for (int k = 0; k < 12; ++k) { const bool a = at >> k & 1, b = pcs >> k & 1; s += a && b ? 4 : b ? -5 : a ? -2 : 0; }
                    if (r == low % 12) s += 2;
                    if (s > best) { best = s; bestR = r; bestT = t; }
                }
        begin(st, 8, bestR, bestT, heldVel_);
    }

    void begun(bool locked)
    {
        running_ = true; locked_ = locked; lastStep_ = lastSong_ = lastMove_ = INT64_MIN; bassTurn_ = 0;
        songBase_ = locked ? (auto_ ? 0.0 : std::floor(beat_ / 4 + 1e-6) * 4) : 0.0;
    }
    int64_t stepAt(int rate, double& in) const
    {
        static const int per[4] = { 2, 4, 3, 6 };
        const int r = per[std::min(3, std::max(0, rate))];
        const double x = beat_ * r + 1e-6;
        int64_t s = (int64_t)std::floor(x);
        in = x - (double)s;
        if ((s & 1) && r != 3 && r != 6 && in < 0.42 * h_.swing) --s;
        return s;
    }
    void advance(Strings& st)
    {
        if (h_.song > 0)
        {
            static const double beats[4] = { 2, 4, 8, 16 };
            const int64_t at = (int64_t)std::floor((beat_ - songBase_) / beats[std::min(3, std::max(0, h_.songBars))] + 1e-6);
            if (at != lastSong_)
            {
                lastSong_ = at;
                const int len = std::min(8, std::max(1, h_.songLen));
                const int k = (int)(((at % len) + len) % len), slot = std::min(7, std::max(0, h_.lane[k] - 1));
                songNow = k + 1;
                chord(st, slot, h_.chordRoot[slot], h_.chordType[slot]);
                if (h_.play == kPlayStrum) stroke(kSweep, 0.8f);
            }
        }
        else songNow = 0;
        double in = 0;
        {                                                              // feet and knees
            const int64_t s = stepAt(h_.moveRate, in);
            if (s != lastMove_)
            {
                lastMove_ = s;
                const int len = std::max(1, h_.moveLen), k = (int)(((s % len) + len) % len);
                moveNow = k + 1;
                uint16_t w = 0;
                for (int r = 0; r < 5; ++r) if (h_.moves[k] >> r & 1) w ^= (uint16_t)(1u << rig_.now().moves[r]);
                workFeet_ = w; dipOn_ = h_.moves[k] >> 5 & 1;
            }
        }
        if (h_.play != kPlayPattern && h_.play != kPlayPicking) { stepNow = 0; return; }
        const bool pickMode = h_.play == kPlayPicking;
        const int len = std::max(1, pickMode ? h_.pickLen : h_.strumLen);
        const int64_t s = stepAt(pickMode ? h_.pickRate : h_.strumRate, in);
        if (s == lastStep_) return;
        const bool first = lastStep_ == INT64_MIN;
        lastStep_ = s;
        const int k = (int)(((s % len) + len) % len);
        stepNow = k + 1;
        if (first && locked_ && in > 0.5) return;                      // too late for this one
        if (pickMode)
        {
            const uint8_t b = h_.bits[k];
            uint16_t done = 0; bool any = false;
            for (int i = 0; i < 6; ++i)
                if (b >> i & 1)
                {
                    const int q = at_.row[i];
                    if (q < 0 || (done >> q & 1)) continue;
                    done |= (uint16_t)(1u << q); any = true;
                    const float v = (vel_ > 0 ? vel_ : 0.8f) * (i < 3 ? 0.55f + 0.6f * h_.thumb : 1.1f - 0.45f * h_.thumb) * (k % 4 == 0 ? 1.0f : 0.86f);
                    later(q, clampf(v, 0.05f, 1), jitter(), 0);
                }
            if (any) ++strokes;
        }
        else if (h_.steps[k] != kRest) stroke(h_.steps[k], (vel_ > 0 ? vel_ : 0.8f) * (h_.accent[k] ? 1.0f : 0.72f));
    }
    float jitter() { return h_.human * 0.012f * rng_.uni(); }

    void stroke(int kind, float v)
    {
        for (auto& p : pend_) p.left = -1;                             // a new stroke takes over from one still on its way
        const float total = 0.004f * std::pow(60.0f, h_.speed), wob = h_.human, start = jitter();
        const float ch = harm_ ? 1.0f : 0.0f;
        ++strokes;
        scoop_ = kind == kChop ? 0 : -2.0f * h_.scoop;
        int s[12], n = 0;
        if (kind == kBass)                                             // the lowest string, then the next one up, as a thumb alternates
        {
            const int a = at_.row[0], b = at_.row[1];
            const int i = (bassTurn_ & 1) && b >= 0 ? b : a;
            ++bassTurn_;
            if (i >= 0) later(i, v, start, 0, -1, ch);
            return;
        }
        for (int i = 0; i < at_.n; ++i) if (at_.grip >> i & 1) s[n++] = i;
        if (!n) return;
        if (kind == kPinch) { for (int k = 0; k < n; ++k) later(s[k], v * 0.86f, start + 0.0012f * k, 0, -1, ch); return; }
        if (kind == kBack)
        {
            std::reverse(s, s + n);
            const int most = std::max(2, (int)(n * (0.55f + 0.45f * h_.upstroke) + 0.5f));
            n = std::min(n, most);
            v *= 0.55f + 0.5f * h_.upstroke;
        }
        const float span = kind == kChop ? total * 0.35f : kind == kBack ? total * 0.8f : total;
        for (int k = 0; k < n; ++k)
        {
            const float u = n > 1 ? (float)k / 5 : 0, at = span * u * (1.25f - 0.25f * u);
            const float lean = kind == kBack ? 1 - 0.05f * k : 0.90f + 0.02f * k;
            later(s[k], clampf(v * lean * (1 + 0.20f * wob * rng_.bi()), 0.04f, 1), start + at * (1 + 0.25f * wob * rng_.bi()), kind == kChop ? 1.0f : 0, -1, ch);
        }
    }
    void touch(Strings& st, int string, float v, float pos, float after = 0)
    {
        if (root_ < 0 && !manual_) chord(st, 0, h_.chordRoot[0], h_.chordType[0]);
        if (after <= 0) { ++strokes; scoop_ = -2.0f * h_.scoop; }
        if (!(at_.chord >> string & 1)) { later(string, v * 0.6f, after, 1, pos); return; }
        later(string, v, after, 0, pos);
    }
    void later(int string, float v, float seconds, float mute, float pos = -1, float chime = 0)
    {
        Pend* q = nullptr;
        for (auto& p : pend_) if (p.left >= 0 && p.string == string && !q) q = &p;
        for (auto& p : pend_) if (p.left < 0 && !q) q = &p;
        if (!q) return;
        q->left = (int)(seconds * fs_); q->string = string; q->vel = v; q->mute = mute; q->pos = pos; q->chime = std::max(chime, h_.chime); q->off = false;
    }
    void sound(Strings& st, const Pend& p)
    {
        const float x = (p.pos > 0 ? p.pos : h_.pos) * std::exp2(std::min(24.0f, bar_.now) / 12.0f) * (1 + 0.12f * h_.human * rng_.bi());        // the hand stays where it is, the string gets shorter
        wob_[p.string] = 0.10f * h_.drift * h_.drift * rng_.bi();
        st.at[p.string] = pitch(p.string);
        st.pluck(p.string, p.vel, x, h_.edge, h_.scrape, p.mute, p.chime);
        if (p.off) st.damp(p.string, releaseTime());
    }
    // Notes and Lead: the keys as they are, each note on the string that has it nearest to the bar
    void legato(Strings& st, int i, int note, int was)
    {
        owner_[i] = note;
        const int d = note - was;
        const float x = x_[i].b + d;
        if (std::abs(d) <= 2 && std::fabs(x) <= 3) x_[i].go(x, footTime(), fs_, kTick);      // a pedal's work
        else
        {
            const float to = clampf(note - openNote(i) - p_[i].b, 0, 30);
            x_[i].go(note - openNote(i) - p_[i].b - to, travel(to), fs_, kTick);
            bar_.go(to, travel(to), fs_, kTick);
        }
        settle_ = 0; st.free(i); st.knock(i, 0.02f);
    }
    void single(Strings& st, int note, float v)
    {
        press(note); vel_ = v;
        manual_ = false; root_ = cur_ = keyed_ = -1;
        const int n = strings();
        if (h_.play == kPlayLead)
            for (int i = 0; i < n; ++i)
                if (owner_[i] >= 0 && std::abs(owner_[i] - note) <= 12 && note - openNote(i) >= 0 && note - openNote(i) <= 26 && st.level(i) > 0.012f) { legato(st, i, note, owner_[i]); return; }
        int best = 0; float score = -1e9f;
        const int pivot = h_.play == kPlayLead ? 7 : 5;
        for (int i = 0; i < n; ++i)
        {
            const int f = note - openNote(i) - (int)std::lround(p_[i].b);
            float s = f < h_.position ? -200.0f + f : f > 24 ? -100.0f - f : -0.55f * std::fabs(f - bar_.b) - 0.14f * std::abs(f - pivot);
            if (owner_[i] == note) s += 400; else if (owner_[i] >= 0) s -= 60; else if (st.level(i) > 0.02f) s -= 2.5f;
            if (s > score) { score = s; best = i; }
        }
        bool alone = true;
        for (int i = 0; i < n; ++i) if (i != best && (owner_[i] >= 0 || st.level(i) > 0.02f))
        {
            if (h_.play == kPlayLead) { owner_[i] = -1; st.damp(i, mix(0.3f, 0.05f, h_.block)); }
            else if (owner_[i] >= 0) alone = false;
            else st.damp(i, std::min(0.25f, releaseTime()));           // what still rings from before would slide along
        }
        const float f = clampf(note - openNote(best) - p_[best].b, 0, 30), t = travel(f);
        const float lim = h_.play == kPlayLead ? 14 * h_.glide : 8 * h_.glide * h_.glide;
        const float from = f + (h_.play == kPlayLead || alone ? clampf(bar_.now - f, -lim, lim) : 0.0f);
        for (int i = 0; i < n; ++i) if (i != best && owner_[i] >= 0) x_[i].go(owner_[i] - openNote(i) - p_[i].b - f, t, fs_, kTick);      // these stay where they sound
        x_[best].jump(from - bar_.now); x_[best].go(note - openNote(best) - p_[best].b - f, t, fs_, kTick);
        bar_.go(f, t, fs_, kTick);
        owner_[best] = note;
        at_ = Hold(); at_.n = n; at_.fret = (int)(f + 0.5f);
        for (int i = 0; i < n; ++i) if (owner_[i] >= 0) at_.chord |= (uint16_t)(1u << i);
        at_.grip = at_.chord;
        scoop_ = -2.0f * h_.scoop; settle_ = 0; ++strokes;
        for (auto& p : pend_) if (p.string == best) p.left = -1;
        later(best, v, 0, 0);
    }

    // ---- where every string sounds ----------------------------------------------------------------------------------------------
    float pitch(int i) const
    {
        const float across = strings() > 1 ? (float)i / (strings() - 1) - 0.5f : 0;
        return openNote(i) + p_[i].now + x_[i].now + wob_[i] + common_ - h_.slant * across;
    }
    void pitches(Strings& st)
    {
        // feet: what the chord wants, what the moves lane changes about it, what is held down on the screen and on the keys
        const uint16_t b = (uint16_t)(((h_.play >= kPlayNotes ? 0 : at_.buttons) ^ workFeet_) | order(h_.feet) | keyFeet_);
        if (b != buttons_)
        {
            buttons_ = b;
            const float t = footTime();
            for (int i = 0; i < strings(); ++i)
            {
                const float to = (float)rig_.offset(i, b);
                if (std::fabs(to - p_[i].b) < 1e-3f) continue;
                if (st.level(i) > 0.004f) p_[i].go(to, t, fs_, kTick); else p_[i].jump(to);
            }
        }
        for (int i = 0; i < strings(); ++i) { x_[i].tick(); p_[i].tick(); }
        bar_.tick();
        const float dt = kTick / fs_;
        scoop_ *= 1 - std::min(1.0f, dt / (0.030f + 0.10f * h_.glide));
        err_ *= 1 - std::min(1.0f, dt / 0.13f);
        dip_ += std::min(1.0f, dt / 0.022f) * ((dipOn_ ? 1.0f : 0.0f) - dip_);
        bendSm_ += std::min(1.0f, dt / 0.007f) * (bend_ - bendSm_);
        // vibrato: the hand starts to roll once the bar has arrived, and it runs a little uneven
        if (bar_.u < 1) settle_ *= 0.97f; else settle_ += dt / 0.28f * (1 - settle_);
        phase_ += h_.vibRate * (1 + 0.10f * h_.human * slow_) * dt; if (phase_ >= 1) { phase_ -= 1; slow_ = rng_.bi(); }
        const float t = phase_ < 0.5f ? 4 * phase_ - 1 : 3 - 4 * phase_;
        const float depth = std::min(1.2f, h_.vibrato * settle_ + wheel_ + shake_ + press_ * h_.press);
        const float vib = t * (1.5f - 0.5f * t * t) * 0.65f * depth;
        const float bar = bar_.now + bendSm_ * h_.bendRange + scoop_ + err_ + vib - dip_;
        st.speed = (bar - barOld_) / dt; barOld_ = bar; st.fret = bar_.now;
        common_ = bar + h_.tune;
        for (int i = 0; i < strings(); ++i) st.at[i] = pitch(i);
    }

    float fs_ = 44100;
    Hands h_;
    Clock c_;
    Rng rng_;
    Rig rig_;
    Hold at_;
    Ramp bar_, x_[12], p_[12];
    Pend pend_[24];
    bool held_[128] = {};
    uint32_t order_[128] = {}, stamp_ = 0;
    int numHeld_ = 0, screen_ = 0, heldWait_ = -1, owner_[12], built_ = -1, footKey_[2] = { -1, -1 };
    uint16_t keyFeet_ = 0, workFeet_ = 0, buttons_ = 0;
    float heldVel_ = 0.8f, vel_ = 0.8f, bend_ = 0, bendSm_ = 0, wheel_ = 0, press_ = 0, phase_ = 0, slow_ = 0, scoop_ = 0, err_ = 0, dip_ = 0, settle_ = 0, shake_ = 0, common_ = 0, barOld_ = 0, wob_[12] = {};
    bool latched_ = false, gate_ = false, running_ = false, locked_ = false, auto_ = false, manual_ = false, dipOn_ = false, harm_ = false;
    int cur_ = -1, root_ = -1, type_ = 0, bassTurn_ = 0, keyed_ = -1;
    bool pedal_ = false, lift_ = false, letGo_ = false;
    int64_t lastStep_ = INT64_MIN, lastSong_ = INT64_MIN, lastMove_ = INT64_MIN;
    double beat_ = 0, blockPos_ = 0, songBase_ = 0;
    int plate_ = -1, plateQuiet_ = 1 << 20, barQuiet_ = 1 << 20;
    float plateY_ = 0, barTouch_ = 0;
};

}  // namespace sz
