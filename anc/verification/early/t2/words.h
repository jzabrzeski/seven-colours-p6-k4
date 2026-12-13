#pragma once
#include <array>

// Each row is a cycle word. The driver checks these rows against the enumeration.
inline constexpr std::array<std::array<unsigned, 5>, 9> words = {{
    {1,13,19,13,19},
    {1,13,19,13,23},
    {1,15,19,13,19},
    {1,15,19,13,23},
    {3,13,19,13,19},
    {3,13,19,13,23},
    {5,13,19,13,19},
    {5,15,19,13,19},
    {7,13,19,13,19}
}};
