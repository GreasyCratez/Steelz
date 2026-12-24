// Where the time goes, block by block: one performance rendered several times, the best time of every block kept, so that what is left is ours and not the computer's.
//     spikes [program ...]     not part of the pass/fail tests: read the numbers
#define GC_PLUGIN_ENTRY(X)
#include "../src/Steelz.cpp"
#include "gz_test.h"
static ::Rig<Steelz> rig;
static mpc::MidiEvent note(bool on, int n, int v) { mpc::MidiEvent e; e.size = 3; e.data[0] = on ? 0x90 : 0x80; e.data[1] = (uint8_t)n; e.data[2] = (uint8_t)v; return e; }
int main(int argc, char** argv)
{
    const char* what[] = { "nothing", "chord", "note off", "guitar", "tuning", "program", "pedal" };
    std::vector<int> progs; for (int i = 1; i < argc; ++i) progs.push_back(std::atoi(argv[i]));
    if (progs.empty()) progs = { 0, 9, 11, 48, 55 };
    for (int pr : progs)
    {
        const int N = 2400; std::vector<double> best(N, 1e9); std::vector<int> did(N, 0);
        for (int pass = 0; pass < 11; ++pass)
        {
            rig.open(44100, pr); rig.playing = true;
            for (int b = 0; b < N; ++b)
            {
                mpc::MidiEvent e = note(true, 36 + (b / 150) % 8, 100); bool send = false; int d = 0;
                if (b % 150 == 20) { send = true; d = 1; }
                if (b % 150 == 140) { e = note(false, 36 + (b / 150) % 8, 0); send = true; d = 2; }
                if (b % 600 == 330) { rig.p->set(kguitar, (float)((b / 600 * 5 + pr) % 16)); d = 3; }
                if (b % 600 == 480) { rig.p->set(ktuning, (float)((b / 600 * 9 + pr) % sz::kTunings)); d = 4; }
                if (b == 1900) { rig.p->setProgram((pr + 7) % 60); d = 5; }
                if (b % 150 == 80) { rig.p->set(kp1, (float)((b / 150) & 1)); d = 6; }
                const double was = rig.spent;
                if (send) rig.block(128, { e }); else rig.block(128);
                best[b] = std::min(best[b], rig.spent - was); if (d) did[b] = d;
            }
        }
        double sum = 0, top[7] = {}; for (int b = 0; b < N; ++b) { sum += best[b]; int k = did[b] ? did[b] : b && did[b - 1] ? did[b - 1] : 0; top[k] = std::max(top[k], best[b]); }
        const double one = 128 / 44100.0 / 100;
        std::printf("program %2d: average %.2f %%, worst block:", pr, sum / N / one);
        for (int k = 0; k < 7; ++k) std::printf(" %s %.1f%%", what[k], top[k] / one);
        std::printf("\n   most expensive blocks:");
        std::vector<int> o(N); for (int b = 0; b < N; ++b) o[b] = b;
        std::sort(o.begin(), o.end(), [&](int a, int b) { return best[a] > best[b]; });
        for (int k = 0; k < 14; ++k) std::printf(" %d(%.1f)", o[k], best[o[k]] / one);
        std::printf("\n");
    }
}
