// The shape of the cover: the list of shapes the user can pick from (right click on the cover), the morph between two outlines, and the menu.
// Included once by ui.h, inside the anonymous namespace of player.cpp.
#pragma once

inline const char* const kCoverShapes[] = {"Cookie12Sided", "Cookie9Sided", "Cookie7Sided", "Cookie6Sided", "Cookie4Sided", "Circle", "Square", "Pill",
                                           "Clover4Leaf", "Clover8Leaf", "Sunny", "Flower", "SoftBurst", "Puffy", "Heart", "Diamond", "Pentagon", "Gem", "Slanted", "Bun"};
constexpr int kCoverShapeCount = static_cast<int>(sizeof(kCoverShapes) / sizeof(kCoverShapes[0]));

bool validCoverShape(const std::string& s) {
    for (const char* n : kCoverShapes) if (s == n) return true;
    return false;
}

constexpr double kMorphSeconds = shapes::kMorphSeconds;
void morphPath(cairo_t* cr, const std::string& a, const std::string& b, double e, double x, double y, double size) {
    static const auto table = loadShapes();
    shapes::morphPath(cr, table, a, b, e, x, y, size);
}
using shapes::morphEase;
