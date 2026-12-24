// Written by tools/guitars.py: do not edit. What choosing a guitar sets.
#pragma once
#include "gp_params.h"
namespace sz {
constexpr int kModels = 16, kLinked = 12;
struct Model { int look; short value[kLinked]; };
constexpr int linkedId[kLinked] = { gp::ktuning, gp::kpickup, gp::kplace, gp::kbody, gp::kblend, gp::kampon, gp::kamp, gp::kcab, gp::kgain, gp::kstrings, gp::kbarmat, gp::ktone };
inline const Model& model(int i)
{
    static const Model m[kModels] = {
        { 0, {28,7,30,0,100,0,7,1,40,4,0,80} },
        { 1, {31,7,30,2,100,0,7,1,40,4,0,80} },
        { 9, {26,7,30,3,100,0,0,1,40,4,1,85} },
        { 2, {27,7,30,4,100,0,0,1,40,4,0,85} },
        { 2, {28,7,30,5,100,0,0,1,40,4,3,85} },
        { 3, {31,0,30,6,0,1,0,1,42,0,0,72} },
        { 4, {17,0,26,6,0,1,0,2,46,0,0,78} },
        { 5, {21,1,34,6,0,1,7,0,48,3,0,80} },
        { 8, {23,2,22,6,0,1,0,2,52,0,0,82} },
        { 10, {8,0,28,6,0,1,1,9,34,0,0,76} },
        { 6, {10,2,26,6,0,1,0,9,40,0,0,78} },
        { 10, {9,0,28,6,0,1,0,9,38,0,0,74} },
        { 6, {5,2,26,6,0,1,1,2,38,0,0,80} },
        { 7, {0,4,28,6,0,1,1,9,32,0,0,80} },
        { 7, {1,5,30,6,0,1,1,9,30,1,0,72} },
        { 7, {2,5,28,6,0,1,6,9,32,1,0,78} },
    };
    return m[i < 0 ? 0 : i >= kModels ? kModels - 1 : i];
}
}  // namespace sz
