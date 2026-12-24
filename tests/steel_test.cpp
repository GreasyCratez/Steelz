// Steelz: what the player relies on, checked on the real plugin class (no host).
//     steel_test basics | rig | tune 0..3 | steel | keys 1..3 | hand | programs 0..3 | random 0..2      one part, so that they can run side by side (tools/build_all.py)
#define GC_PLUGIN_ENTRY(X)
#include "../src/Steelz.cpp"
#include "gz_test.h"
using E = mpc::MidiEvent;

struct Tested : Steelz { using Steelz::player_; using Steelz::strings_; };
static ::Rig<Tested> rig;
static char s[300];
static E cc(int c, int v) { E e; e.size = 3; e.data[0] = 0xB0; e.data[1] = (uint8_t)c; e.data[2] = (uint8_t)v; return e; }
static bool shown = std::getenv("SHOW") != nullptr;

static double pitch(const std::vector<float>& x, double rate, double about, double from = 0.35)   // autocorrelation peak, interpolated
{
    const int N = 16384; const int off = (int)(from * rate);
    auto ac = [&](int lag) { double v = 0; for (int i = 0; i < N; ++i) v += (double)x[off + i] * x[off + i + lag]; return v; };
    const int many = std::max(1, (int)(0.045 * about));
    const int c = (int)(many * rate / about); int best = c; double top = -1e9;
    for (int k = (int)(c * 0.985); k <= (int)(c * 1.015) + 1; ++k) { const double v = ac(k); if (v > top) { top = v; best = k; } }
    const double a = ac(best - 1), b = top, d = ac(best + 1);
    return many * rate / (best + 0.5 * (a - d) / (a - 2 * b + d));
}
static void plain(int tun = 0)                                         // nothing that moves a note
{
    for (int i = 1; i < kSound; ++i) if (!(i >= kp1 && i <= knecky)) rig.p->set(i, rig.p->param(i).def);
    for (int i : { khuman, kdrift, kvib, kscoop, ksweet, kcouple, kroom, kecho, kswell, kscrape, knoise, kage }) rig.p->set(i, 0);
    rig.p->set(ktuning, (float)tun); rig.p->set(kmovepat, 0);
}

static void solver()
{
    static sz::Rig r; int whole = 0, tries = 0, wrong = 0, bare = 0, thirds = 0, couldThird = 0, pure = 0; double spent = 0, worst = 0;
    std::string which;
    for (int t = 0; t < sz::kTunings; ++t)
    {
        r.build(t); int here = 0, all = 0; float jump = 0; int at = 5;
        for (int full = 0; full < 2; ++full) for (int type = 0; type < sz::kTypes; ++type) for (int root = 0; root < 12; ++root) for (int v = 0; v < sz::kVoicings; ++v)
        {
            sz::Ask q; q.root = root; q.type = type; q.voicing = v; q.full = full; q.close = at;
            const auto a = std::chrono::steady_clock::now();
            const sz::Hold h = r.find(q);
            const double us = std::chrono::duration<double>(std::chrono::steady_clock::now() - a).count() * 1e6; spent += us; worst = std::max(worst, us);
            uint16_t have = 0; const uint16_t tones = sz::typeTones(type); bool ok = h.chord && h.grip && !(h.grip & ~h.chord) && h.fret >= 0 && h.fret <= 24 && h.row[0] >= 0;
            for (int i = 0; i < sz::tuning(t).n; ++i) if (h.chord >> i & 1) { const int p = sz::mod12(sz::tuning(t).open[i] + r.offset(i, h.buttons) + h.fret + h.extra[i] - root); have |= (uint16_t)(1u << p); ok = ok && (tones >> p & 1); }
            for (int k = 0; k < 6; ++k) ok = ok && h.row[k] >= 0 && (h.chord >> h.row[k] & 1);
            wrong += !ok;
            if (full && v == 1) { ++tries; ++all; const bool w = (tones & ~have & ~0x80u) == 0; whole += w; here += w; jump += std::abs(h.fret - at); }
            if (!full && v == 1) { const uint16_t third = tones & 0x18; if (third) { ++couldThird; thirds += (have & third) != 0; } pure += sz::Rig::bits(have) == sz::Rig::bits(tones); ++bare; }
            at = h.fret;
        }
        std::snprintf(s, sizeof s, " %s %d%%", sz::tuning(t).name, 100 * here / all); which += s; (void)jump;
    }
    if (shown) std::printf("%s\n", which.c_str());
    std::snprintf(s, sizeof s, "chords: every string that sounds belongs to the chord (%d wrong)", wrong); check(!wrong, s);
    std::snprintf(s, sizeof s, "chords: Full has every note but perhaps the fifth in %d of %d", whole, tries); check(whole > 0.97 * tries, s);
    std::snprintf(s, sizeof s, "chords: True Steel keeps the third in %d of %d, is whole in %d of %d", thirds, couldThird, pure, bare); check(thirds > 0.6 * couldThird, s);
    std::printf("     one search takes %.0f us on this computer, at most %.0f\n", spent / (sz::kTunings * 2 * sz::kTypes * 12 * sz::kVoicings), worst);
    // what every steel player knows: E9, third fret, no pedals: G; A and B down: C on the same fret; A alone with the E lever: C# minor's family
    r.build(0); sz::Ask q; q.close = 3; q.root = 7; sz::Hold h = r.find(q); check(h.fret == 3 && h.buttons == 0, "E9: G at the third fret with no pedal");
    q.path = 0.2f; q.root = 0; h = r.find(q); check(h.fret == 3 && h.buttons == 3, "E9: from there to C with pedals A and B, the bar stays");
    q.path = 1; q.root = 0; h = r.find(q); check(h.fret != 3 && h.buttons == 0, "E9: or with the bar alone");
}

static void tuned(int slice)
{
    // every string of every tuning in tune, open and up the neck
    double worst = 0; std::string which; int silent = 0, tries = 0;
    for (int t = 0; t < sz::kTunings; ++t)
        for (int f : { 0, 5, 12 })
        {
            if (slice >= 0 && t % 4 != slice) continue;
            rig.open(); plain(t); rig.p->set(kampon, 0); rig.p->set(kblend, 0); rig.block(128); rig.run(0.05);
            const int n = sz::tuning(t).n;
            rig.p->set(kneckx, sz::Player::placeOf((float)f)); rig.block(128); rig.run(0.8);
            for (int i = 0; i < n; ++i)
            {
                rig.p->player_.finger(rig.p->strings_, (i + 0.5f) / n, 0.5f, true); rig.p->player_.finger(rig.p->strings_, (i + 0.5f) / n, 0.5f, false);
                rig.run(0.3); rig.p->player_.finger(rig.p->strings_, (i + 0.5f) / n, 0.5f, false);
                const double hz = 440 * std::pow(2.0, (sz::tuning(t).open[i] + f - 69) / 12.0), c = 1200 * std::log2((rig.run(1.0), pitch(rig.l, rig.rate, hz)) / hz);
                ++tries; if (rig.p->strings_.level(i) < 0.002f) ++silent;
                if (std::fabs(c) > std::fabs(worst)) { worst = c; std::snprintf(s, sizeof s, " (%s, string %d, fret %d)", sz::tuning(t).name, n - i, f); which = s; }
                rig.p->strings_.damp(i, 0.02f); rig.run(0.25);
            }
        }
    std::snprintf(s, sizeof s, "%d strings in tune, open, fifth and twelfth fret (furthest %+.1f cents%s, %d silent)", tries, worst, which.c_str(), silent); check(std::fabs(worst) < 7 && !silent, s);
}

static void steel()
{
    // sliding keeps the energy: an octave up and an octave down, against staying put
    auto slid = [&](float from, float to) {
        rig.open(); plain(0); rig.p->set(kampon, 0); rig.p->set(kblend, 0); rig.p->set(ksnap, 0); rig.block(128); rig.run(0.05);
        rig.p->set(kneckx, sz::Player::placeOf(from)); rig.block(128); rig.run(0.6);
        rig.p->player_.finger(rig.p->strings_, 0.55f, 0.5f, false); rig.run(0.3); const float a = rig.run(0.1);
        for (int k = 1; k <= 60; ++k) { rig.p->set(kneckx, sz::Player::placeOf(from + (to - from) * k / 60)); rig.run(0.01); }
        rig.run(0.1); return 20 * std::log10(rig.run(0.1) / a); };
    const float still = slid(6, 6.01f), up = slid(3, 15), down = slid(15, 3);
    std::snprintf(s, sizeof s, "an octave of slide: %.1f dB up, %.1f dB down, %.1f dB standing still", up, down, still); check(up > still - 11 && down > still - 11 && up < 6 && down < 6 && rig.finite, s);
    // pedals pull strings that ring: E9, fret 0, A pedal: string 5 from B to C#
    rig.open(); plain(0); rig.p->set(kampon, 0); rig.p->set(kblend, 0); rig.block(128); rig.p->set(kneckx, sz::Player::placeOf(3)); rig.block(128); rig.run(0.5);
    rig.p->player_.finger(rig.p->strings_, 5.5f / 10, 0.5f, false); rig.run(0.3);
    const int note = sz::tuning(0).open[5] + 3; const double a = pitch((rig.run(0.8), rig.l), rig.rate, 440 * std::pow(2.0, (note - 69) / 12.0));
    rig.p->set(kf1, 1); rig.block(128); rig.run(0.5); const double b = pitch((rig.run(0.8), rig.l), rig.rate, 440 * std::pow(2.0, (note + 2 - 69) / 12.0));
    std::snprintf(s, sizeof s, "pedal A pulls a ringing string up a whole tone (%.0f cents)", 1200 * std::log2(b / a)); check(std::fabs(1200 * std::log2(b / a) - 200) < 5, s);
    rig.run(0.4); check(rig.p->get(ko1) == 1 && rig.p->get(ko2) == 0, "and its lamp is lit");
    // the solver's pedals light too; the other pedal order moves them
    rig.open(); plain(0); rig.p->set(kpath, 0); rig.p->set(kplay, 0); rig.block(128); rig.run(2.2);
    rig.p->set(kc1r, 7); rig.p->set(kc2r, 0); rig.block(128); rig.p->set(kp1, 1); rig.block(128); rig.run(0.6); rig.p->set(kp2, 1); rig.block(128); rig.run(0.6);
    const bool ab = rig.p->get(ko1) == 1 && rig.p->get(ko2) == 1 && rig.p->get(ko3) == 0;
    rig.p->set(korder, 1); rig.block(128); rig.run(0.6);
    check(ab && rig.p->get(ko1) == 0 && rig.p->get(ko2) == 1 && rig.p->get(ko3) == 1, "G to C on E9 presses A and B; with the other order they are the pedals 2 and 3");
    // choosing a guitar brings its tuning, pickup and body
    int right = 0; for (int g = 0; g < sz::kModels; ++g) { rig.open(); rig.block(128); rig.p->set(kguitar, (float)g); rig.block(128); rig.block(128); bool ok = true; for (int k = 0; k < sz::kLinked; ++k) if (g != 13) ok = ok && std::fabs(rig.p->get(sz::linkedId[k]) - (float)sz::model(g).value[k]) < 1e-3f; right += ok; }
    std::snprintf(s, sizeof s, "choosing a guitar sets it up (%d of %d)", right, sz::kModels); check(right == sz::kModels, s);
    for (int g = 0; g < sz::kModels; ++g)
    {
        rig.open(); rig.block(128); rig.p->set(kguitar, (float)g); rig.p->set(kplay, 0); rig.block(128); rig.run(0.2); rig.p->set(kp1, 1); rig.block(128); const float top = rig.run(1.5);
        double e = 0; for (float x : rig.l) e += x * x;
        if (shown) std::printf("     %-12s peak %.2f, %.1f dB\n", rig.p->param(kguitar).choices[(size_t)g].c_str(), top, 10 * std::log10(e / rig.l.size()));
        if (top < 0.02f || !rig.finite) { ++failures; std::printf("FAIL guitar %d is silent\n", g); }
    }
}

static void keysOn(int only)
{
    static const char* const names[] = { "PADS", "CHORD", "STRINGS", "NOTES" };
    for (int mode = 1; mode < 4; ++mode)
    {
        if (only > 0 && mode != only) continue;
        int dead = 0, rings = 0, tries = 0; std::string which;
        for (bool running : { false, true })
        {
            rig.open(); rig.p->set(kkeymode, (float)mode); rig.p->set(kcouple, 0); rig.p->set(krelease, 10); rig.p->set(kroom, 0); rig.p->set(kecho, 0); rig.run(0.1); rig.playing = running; rig.ppq = 0.13;
            for (int k = 24; k <= 108; ++k)
            {
                if (mode == 2 && k >= 35 && k < 48) continue;          // those are the pedals
                rig.block(128, { E::noteOn(0, k, 100) }); const float a = rig.run(0.09); rig.run(0.05);
                rig.block(128, { E::noteOff(0, k) }); rig.run(0.55); const float b = rig.run(0.03);
                ++tries; if (a < 0.012f) { ++dead; which += " " + std::to_string(k); } if (b > 0.25f * a) { ++rings; which += " (" + std::to_string(k) + ")"; }
            }
        }
        std::snprintf(s, sizeof s, "KEYS on %s: all keys 24 to 108 sound within 90 ms and stop (%d of %d silent, %d ring on)", names[mode], dead, tries, rings);
        check(!dead && !rings, s + which.substr(0, 90));
        rig.open(); rig.p->set(kkeymode, (float)mode); rig.p->set(kroom, 0); rig.block(128);
        rig.block(32, { E::noteOn(0, 55, 100), E::noteOff(0, 55, 20) }); const float a = rig.run(0.2); rig.run(3.5); const float b = rig.run(0.1);
        std::snprintf(s, sizeof s, "KEYS on %s: a key shorter than its stroke still plays and stops (%.3f, then %.4f)", names[mode], a, b); check(a > 0.01f && b < 0.01f, s);
        rig.open(); rig.p->set(kkeymode, (float)mode); rig.p->set(kroom, 0); rig.block(128);
        rig.block(128, { cc(64, 127) }); rig.block(128, { E::noteOn(0, 55, 100) }); rig.run(0.1); rig.block(128, { E::noteOff(0, 55) }); rig.run(0.5); const float c = rig.run(0.1);
        rig.block(128, { cc(64, 0) }); rig.run(1.8); const float d = rig.run(0.1);
        std::snprintf(s, sizeof s, "KEYS on %s: the pedal holds it, and lets it go (%.3f, then %.4f)", names[mode], c, d); check(c > 0.01f && d < 0.3f * c, s);
    }
}

static void byHand()
{
    // NOTES: every key sounds its own note, one after another and two at a time
    double worst = 0; int off = 0;
    for (int k = 40; k <= 88; k += 1)
    {
        rig.open(); plain(0); rig.p->set(kkeymode, 3); rig.p->set(kampon, 0); rig.block(128); rig.run(0.05);
        rig.block(128, { E::noteOn(0, 60, 90) }); rig.run(0.3); rig.block(128, { E::noteOn(0, k == 60 ? 61 : k, 100) }); rig.run(0.6);
        float e0 = 99, e1 = 99; const int want = k == 60 ? 61 : k;
        for (int i = 0; i < 10; ++i) if (rig.p->strings_.level(i) > 0.003f) { e0 = std::min(e0, std::fabs(rig.p->strings_.note(i) - 60)); e1 = std::min(e1, std::fabs(rig.p->strings_.note(i) - want)); }
        worst = std::max(worst, (double)std::max(e0, e1)); off += e0 > 0.02f || e1 > 0.02f;
    }
    std::snprintf(s, sizeof s, "NOTES: a held note stays while another one comes, both in tune (%d of 49 off, furthest %.2f semitones)", off, worst); check(!off, s);
    // LEAD: the second note is a slide on the same string, no new pluck
    rig.open(); plain(0); rig.p->set(kplay, 4); rig.p->set(kampon, 0); rig.block(128); rig.block(128, { E::noteOn(0, 64, 100) }); rig.run(0.5);
    int was = 0; for (int i = 0; i < 10; ++i) if (rig.p->strings_.level(i) > rig.p->strings_.level(was)) was = i;
    rig.block(128, { E::noteOn(0, 69, 100) }); rig.run(0.5); int now = 0; for (int i = 0; i < 10; ++i) if (rig.p->strings_.level(i) > rig.p->strings_.level(now)) now = i;
    check(was == now && std::fabs(rig.p->strings_.note(now) - 69) < 0.03f, "LEAD: legato slides on the string that rings");
    rig.block(128, { E::noteOff(0, 69) }); rig.run(0.5); check(std::fabs(rig.p->strings_.note(now) - 64) < 0.03f, "LEAD: and back when the key is let go");
    // STRINGS: key by key across the guitar, then the pedals in the bass
    int right = 0;
    rig.open(); rig.p->set(kkeymode, 2); rig.p->set(kcouple, 0); rig.block(128); rig.run(0.1);
    for (int i = 0; i < 10; ++i)
    {
        rig.block(128, { E::noteOn(0, 48 + i, 100) }); rig.run(0.05); int most = 0; for (int q = 1; q < 10; ++q) if (rig.p->strings_.level(q) > rig.p->strings_.level(most)) most = q;
        right += most == i; rig.block(128, { E::noteOff(0, 48 + i) }); rig.run(1.5);
    }
    std::snprintf(s, sizeof s, "STRINGS: C3 and up are the ten strings in order (%d of 10)", right); check(right == 10, s);
    rig.run(1); rig.block(128, { E::noteOn(0, 36, 100) }); rig.run(0.5); const uint16_t f0 = rig.p->player_.buttonsNow(); rig.block(128, { E::noteOff(0, 36) }); rig.run(0.2); const uint16_t f1 = rig.p->player_.buttonsNow();
    check(((f0 ^ f1) == 1 || f0 == f1) && f0 & 1, "STRINGS: C2 holds the first pedal down");
    rig.open(); rig.p->set(kkeymode, 1); rig.p->set(kkeychord, 5); rig.block(128); rig.p->setProgram(rig.p->numPrograms() - 1); rig.block(128); rig.block(128);
    check(rig.p->get(kkeymode) == 1 && rig.p->get(kkeychord) == 5, "a program leaves KEYS and its chord alone");
    rig.open(); rig.run(0.1); rig.p->set(kkeychord, 3); rig.block(128); check(rig.p->get(kkeymode) == 1 && rig.p->get(kkeychord) == 3, "choosing a chord for the keys turns CHORD on");
    rig.open(); rig.p->set(kroom, 0); rig.run(0.1); rig.block(128, { E::noteOn(0, 36, 100) }); rig.run(0.5); rig.p->set(kkeymode, 3); rig.run(2.5); const float q = rig.run(0.2);
    rig.block(128, { E::noteOff(0, 36) }); rig.p->set(kkeymode, 0); const float r = rig.run(0.5);
    check(q < 0.01f && r < 0.01f, "another KEYS button ends what the old one held, and it does not come back");
}

static void basics()
{
    rig.open(); rig.p->set(0, rig.p->get(0)); check(rig.run(3) < 1e-5f, "silent after loading");
    double worst = 0;
    for (int note : { 40, 45, 52, 57, 64, 69, 76, 83 })
    {
        rig.open(); plain(); rig.p->set(kplay, 3); rig.block(128); rig.block(128, { E::noteOn(0, note, 100) }); rig.run(1.2);
        const double hz = 440 * std::pow(2.0, (note - 69) / 12.0), c = 1200 * std::log2(pitch(rig.l, rig.rate, hz) / hz);
        if (shown) std::printf("     note %d %+.2f\n", note, c);
        if (std::fabs(c) > std::fabs(worst)) worst = c;
    }
    std::snprintf(s, sizeof s, "single notes in tune through the amp, E2 to B5 (furthest %+.1f cents)", worst); check(std::fabs(worst) < 6, s);
    // a pattern stands on the song's grid, whatever the block size: count strokes
    for (int block : { 32, 128, 500 })
    {
        rig.open(); plain(); for (int i = 0; i < 16; ++i) rig.p->set(ks01 + i, i % 4 ? 0.f : 1.f);
        rig.p->set(kplay, 1); rig.p->set(kswing, 0); rig.block(64);
        rig.playing = true; rig.ppq = 3.9; rig.bpm = 97; int old = rig.p->player_.strokes, n = 0; double off = 0; bool down = false;
        while (rig.ppq < 7.4)
        {
            const double p0 = rig.ppq;
            if (!down) { rig.block(block, { E::noteOn(0, 36, 100) }); down = true; old = rig.p->player_.strokes; continue; }
            rig.block(block);
            if (rig.p->player_.strokes != old) { ++n; old = rig.p->player_.strokes; const double b = std::round(rig.ppq); off = std::max(off, (b < p0 ? p0 - b : std::max(0.0, b - rig.ppq)) * 60000 / rig.bpm); }
        }
        std::snprintf(s, sizeof s, "strokes start in the block of their beat, blocks of %d (%d of 4)", block, n); check(n == 4 && off < 1, s);
    }
    rig.open(); rig.p->set(kplay, 0); rig.block(128); rig.p->set(kp3, 1); check(rig.run(1) > 0.02f, "a chord pad on the screen plays");
    int right = 0;
    for (int k = 0; k < 10; ++k)
    {
        rig.open(); rig.p->set(kplay, 0); rig.p->set(kcouple, 0); rig.block(128); rig.run(2.2);
        rig.p->set(kneckx, 0.3f); rig.block(128); rig.run(0.3);         // the bar in the hand: every string is there to be played
        rig.p->set(kplate, 1 - (k + 0.5f) / 10); rig.block(128); rig.run(0.6);
        int top = 0, moving = 0; for (int i = 0; i < 12; ++i) { if (rig.p->get(kw1 + i) > rig.p->get(kw1 + top)) top = i; moving += rig.p->get(kw1 + i) > 0; }
        right += top == k && moving == 1;
    }
    std::snprintf(s, sizeof s, "a tap plucks the string under it (%d of 10)", right); check(right == 10, s);
    rig.open(); rig.p->set(kplay, 0); rig.block(128); rig.run(2.2); rig.p->set(kneckx, 0.3f); rig.block(128); rig.run(0.3); rig.p->set(kplate, 0.98f); rig.block(128); rig.run(0.02);
    for (int i = 1; i <= 8; ++i) { rig.p->set(kplate, 0.98f - 0.12f * i); rig.run(0.012); }
    rig.run(0.7); int rang = 0; for (int i = 0; i < 12; ++i) rang += rig.p->get(kw1 + i) > 0;
    std::snprintf(s, sizeof s, "a brush across rings the strings (%d of 10)", rang); check(rang == 10, s);
    // the bar follows the finger and settles on a fret; a chord pad takes it back
    rig.open(); plain(); rig.block(128); rig.run(2.2); rig.p->set(kneckx, sz::Player::placeOf(7.3f)); rig.block(128); rig.run(0.5);
    check(rig.p->player_.manual() && std::fabs(rig.p->player_.barNow() - 7.06f) < 0.05f, "the bar goes to the finger and finds the fret");
    check(std::fabs(rig.p->get(kbarx) - sz::Player::placeOf(7.06f)) < 0.01f, "and is drawn there");
    rig.p->set(kp2, 1); rig.block(128); rig.run(0.5); check(!rig.p->player_.manual(), "a chord pad takes it back");
    rig.open(); rig.block(128); rig.p->set(kstrumpat, 5); rig.block(128); rig.block(128); check(rig.p->get(ks05) == 5 && rig.p->get(ks01) == 0, "the Strumming knob writes the grid");
    rig.p->set(ks02, 4); rig.block(128); check(rig.p->get(ks02) == 4, "one step stays as it was set");
    rig.p->set(kmovepat, 1); rig.block(128); rig.block(128); check(rig.p->get(km105) == 1 && rig.p->get(km205) == 1 && rig.p->get(km101) == 0, "the Movement knob writes its grid");
    { rig.p->set(kkey, 2); rig.block(128); rig.p->set(kkey, 9); const float root = rig.p->get(kc1r); rig.block(128); check((int)(rig.p->get(kc1r) - root + 12) % 12 == 7, "Key moves the chords"); }
    // Swell: the start of a stroke is soft
    auto start = [&](float w) { rig.open(); plain(); rig.p->set(kswell, w); rig.p->set(kplay, 0); rig.block(128); rig.p->set(kp1, 1); rig.block(128); const float a = rig.run(0.06); rig.run(0.6); return a / rig.run(0.2); };
    const float hard = start(0), soft = start(100); std::snprintf(s, sizeof s, "Swell takes the pick away (attack %.2f, with Swell %.2f of the sound after it)", hard, soft); check(soft < 0.4f * hard, s);
}

int main(int argc, char** argv)
{
    const std::string part = argc > 1 ? argv[1] : "all"; const int slice = argc > 2 ? std::atoi(argv[2]) : -1;
    auto on = [&part](const char* w) { return part == "all" || part == w; };
    if (on("rig")) solver();
    if (on("tune")) tuned(slice);
    if (on("steel")) steel();
    if (on("keys")) keysOn(slice);
    if (on("hand")) byHand();
    if (on("basics")) basics();
    if (on("programs"))
    {
        rig.open(); int bad = 0; float loudest = 0; double slowest = 0, balance = 0; std::string which, heavy;
        for (int n = 0; n < rig.p->numPrograms(); ++n)
        {
            if (slice >= 0 && n % 4 != slice) continue;
            rig.open(44100, n); rig.playing = true; rig.spent = rig.seconds = 0;
            const int key = (int)rig.p->get(kplay) >= 3 ? 57 : 36;
            rig.block(128, { E::noteOn(0, key, 100) }); const float a = rig.run(2.5);
            double x = 1e-12, y = 1e-12; for (size_t i = 0; i < rig.l.size(); ++i) { x += rig.l[i] * rig.l[i]; y += rig.r[i] * rig.r[i]; }
            balance = std::max(balance, std::fabs(10 * std::log10(x / y)));
            if (rig.spent / rig.seconds > slowest) { slowest = rig.spent / rig.seconds; heavy = rig.p->programName(n); }
            rig.block(128, { E::noteOff(0, key) }); rig.playing = false; rig.run(18); const float tail = rig.run(1);
            if (a < 0.03f || !rig.finite || rig.top > 1 || tail > 0.02f) { ++bad; which += std::string(" ") + rig.p->programName(n) + (tail > 0.02f ? "(rings on)" : ""); }
            loudest = std::max(loudest, rig.top);
        }
        std::snprintf(s, sizeof s, "%d programs play, stay in range and end (loudest %.2f)%s", rig.p->numPrograms(), loudest, which.c_str()); check(!bad, s);
        std::snprintf(s, sizeof s, "left and right agree within %.1f dB", balance); check(balance < 7, s);
        std::printf("     heaviest program %s: %.2f %% of one core of this computer\n", heavy.c_str(), 100 * slowest);
    }
    unsigned seed = 1; auto rnd = [&seed] { seed = seed * 1664525u + 1013904223u; return (seed >> 8) / 16777216.0f; };
    if (on("random")) for (int which = 0; which < 3; ++which)
    {
        if (slice >= 0 && which != slice) continue;
        const double sr = which == 0 ? 44100 : which == 1 ? 48000 : 96000;
        rig.open(sr); rig.inside = 0; rig.playing = true;
        for (int k = 0; k < 3000; ++k)
        {
            if (k % 3 == 0) { const int i = (int)(rnd() * kSound); const auto& q = rig.p->param(i); float v = q.min + rnd() * (q.max - q.min); if (q.kind != mpc::Param::Kind::Float) v = std::round(v); rig.p->set(i, v); }
            if (k % 7 == 0) rig.p->set(rnd() < 0.5f ? kneckx : knecky, rnd());
            if (k % 200 == 199) rig.ppq = rnd() * 64;
            if (k % 40 == 39) rig.p->set(rnd() < 0.7f ? kkeymode : kkeychord, std::floor(rnd() * 4));
            if (k % 50 == 49) rig.block(16, { cc(64, rnd() < 0.5f ? 0 : 127), cc(1, (int)(rnd() * 127)), cc(11, (int)(rnd() * 127)) });
            if (k % 333 == 332) rig.p->setProgram((int)(rnd() * rig.p->numPrograms()));
            const int n = 1 + (int)(rnd() * 511), note = 24 + (int)(rnd() * 72);
            if (rnd() < 0.3f) rig.block(n, { E::noteOn(0, note, 1 + (int)(rnd() * 126)) });
            else if (rnd() < 0.4f) rig.block(n, { E::noteOff(0, note) });
            else rig.block(n);
        }
        std::snprintf(s, sizeof s, "random use at %.0f Hz (peak %.2f)", sr, rig.top); check(rig.finite && rig.top <= 1, s);
        std::snprintf(s, sizeof s, "process() allocates nothing (%ld)", rig.inside); check(!rig.inside, s);
    }
    std::printf(failures ? "%d FAILED\n" : "all passed\n", failures);
    return failures != 0;
}
