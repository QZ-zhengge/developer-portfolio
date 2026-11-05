// Color Chooser - 一个原生 Win32 图形化色彩选择应用
// 左侧：调色盘（色相/饱和度圆盘）+ 亮度滑条 + 全部标准十六进制色彩网格
// 右侧：已选色彩列表，自动生成对应的十六进制编号，点击复制
#define UNICODE
#define _UNICODE
#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include <math.h>
#include <wchar.h>
#include <vector>
#include <string>
#include <algorithm>
using std::min;
using std::max;

#pragma comment(lib, "msimg32.lib")
#pragma comment(linker, "\"/manifestdependency:type='win32' name='Microsoft.Windows.Common-Controls' version='6.0.0.0' processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'\"")

static const double PI = 3.141592653589793;

// ---------------- 颜色工具 ----------------
static COLORREF HSVtoRGB(double h, double s, double v) {
    h = fmod(h, 360.0); if (h < 0) h += 360.0;
    double c = v * s;
    double x = c * (1.0 - fabs(fmod(h / 60.0, 2.0) - 1.0));
    double m = v - c;
    double r = 0, g = 0, b = 0;
    if      (h < 60)  { r = c; g = x; b = 0; }
    else if (h < 120) { r = x; g = c; b = 0; }
    else if (h < 180) { r = 0; g = c; b = x; }
    else if (h < 240) { r = 0; g = x; b = c; }
    else if (h < 300) { r = x; g = 0; b = c; }
    else              { r = c; g = 0; b = x; }
    BYTE R = (BYTE)((r + m) * 255.0 + 0.5);
    BYTE G = (BYTE)((g + m) * 255.0 + 0.5);
    BYTE B = (BYTE)((b + m) * 255.0 + 0.5);
    return RGB(R, G, B);
}

static void RGBtoHSV(COLORREF col, double& h, double& s, double& v) {
    double R = GetRValue(col) / 255.0;
    double G = GetGValue(col) / 255.0;
    double B = GetBValue(col) / 255.0;
    double mx = std::max({ R, G, B });
    double mn = std::min({ R, G, B });
    double d = mx - mn;
    v = mx;
    if (d < 1e-9) { h = 0; s = 0; return; }
    s = d / mx;
    if      (mx == R) h = 60.0 * ((G - B) / d);
    else if (mx == G) h = 60.0 * ((B - R) / d + 2.0);
    else              h = 60.0 * ((R - G) / d + 4.0);
    if (h < 0) h += 360.0;
}

// ---------------- 标准十六进制色彩（CSS 命名色，共 147 个） ----------------
struct NamedColor { const wchar_t* name; const wchar_t* hex; COLORREF rgb; };

static NamedColor g_named[] = {
    { L"aliceblue", L"#F0F8FF", 0 }, { L"antiquewhite", L"#FAEBD7", 0 },
    { L"aqua", L"#00FFFF", 0 }, { L"aquamarine", L"#7FFFD4", 0 },
    { L"azure", L"#F0FFFF", 0 }, { L"beige", L"#F5F5DC", 0 },
    { L"bisque", L"#FFE4C4", 0 }, { L"black", L"#000000", 0 },
    { L"blanchedalmond", L"#FFEBCD", 0 }, { L"blue", L"#0000FF", 0 },
    { L"blueviolet", L"#8A2BE2", 0 }, { L"brown", L"#A52A2A", 0 },
    { L"burlywood", L"#DEB887", 0 }, { L"cadetblue", L"#5F9EA0", 0 },
    { L"chartreuse", L"#7FFF00", 0 }, { L"chocolate", L"#D2691E", 0 },
    { L"coral", L"#FF7F50", 0 }, { L"cornflowerblue", L"#6495ED", 0 },
    { L"cornsilk", L"#FFF8DC", 0 }, { L"crimson", L"#DC143C", 0 },
    { L"cyan", L"#00FFFF", 0 }, { L"darkblue", L"#00008B", 0 },
    { L"darkcyan", L"#008B8B", 0 }, { L"darkgoldenrod", L"#B8860B", 0 },
    { L"darkgray", L"#A9A9A9", 0 }, { L"darkgreen", L"#006400", 0 },
    { L"darkgrey", L"#A9A9A9", 0 }, { L"darkkhaki", L"#BDB76B", 0 },
    { L"darkmagenta", L"#8B008B", 0 }, { L"darkolivegreen", L"#556B2F", 0 },
    { L"darkorange", L"#FF8C00", 0 }, { L"darkorchid", L"#9932CC", 0 },
    { L"darkred", L"#8B0000", 0 }, { L"darksalmon", L"#E9967A", 0 },
    { L"darkseagreen", L"#8FBC8F", 0 }, { L"darkslateblue", L"#483D8B", 0 },
    { L"darkslategray", L"#2F4F4F", 0 }, { L"darkslategrey", L"#2F4F4F", 0 },
    { L"darkturquoise", L"#00CED1", 0 }, { L"darkviolet", L"#9400D3", 0 },
    { L"deeppink", L"#FF1493", 0 }, { L"deepskyblue", L"#00BFFF", 0 },
    { L"dimgray", L"#696969", 0 }, { L"dimgrey", L"#696969", 0 },
    { L"dodgerblue", L"#1E90FF", 0 }, { L"firebrick", L"#B22222", 0 },
    { L"floralwhite", L"#FFFAF0", 0 }, { L"forestgreen", L"#228B22", 0 },
    { L"fuchsia", L"#FF00FF", 0 }, { L"gainsboro", L"#DCDCDC", 0 },
    { L"ghostwhite", L"#F8F8FF", 0 }, { L"gold", L"#FFD700", 0 },
    { L"goldenrod", L"#DAA520", 0 }, { L"gray", L"#808080", 0 },
    { L"green", L"#008000", 0 }, { L"greenyellow", L"#ADFF2F", 0 },
    { L"grey", L"#808080", 0 }, { L"honeydew", L"#F0FFF0", 0 },
    { L"hotpink", L"#FF69B4", 0 }, { L"indianred", L"#CD5C5C", 0 },
    { L"indigo", L"#4B0082", 0 }, { L"ivory", L"#FFFFF0", 0 },
    { L"khaki", L"#F0E68C", 0 }, { L"lavender", L"#E6E6FA", 0 },
    { L"lavenderblush", L"#FFF0F5", 0 }, { L"lawngreen", L"#7CFC00", 0 },
    { L"lemonchiffon", L"#FFFACD", 0 }, { L"lightblue", L"#ADD8E6", 0 },
    { L"lightcoral", L"#F08080", 0 }, { L"lightcyan", L"#E0FFFF", 0 },
    { L"lightgoldenrodyellow", L"#FAFAD2", 0 }, { L"lightgray", L"#D3D3D3", 0 },
    { L"lightgreen", L"#90EE90", 0 }, { L"lightgrey", L"#D3D3D3", 0 },
    { L"lightpink", L"#FFB6C1", 0 }, { L"lightsalmon", L"#FFA07A", 0 },
    { L"lightseagreen", L"#20B2AA", 0 }, { L"lightskyblue", L"#87CEFA", 0 },
    { L"lightslategray", L"#778899", 0 }, { L"lightslategrey", L"#778899", 0 },
    { L"lightsteelblue", L"#B0C4DE", 0 }, { L"lightyellow", L"#FFFFE0", 0 },
    { L"lime", L"#00FF00", 0 }, { L"limegreen", L"#32CD32", 0 },
    { L"linen", L"#FAF0E6", 0 }, { L"magenta", L"#FF00FF", 0 },
    { L"maroon", L"#800000", 0 }, { L"mediumaquamarine", L"#66CDAA", 0 },
    { L"mediumblue", L"#0000CD", 0 }, { L"mediumorchid", L"#BA55D3", 0 },
    { L"mediumpurple", L"#9370DB", 0 }, { L"mediumseagreen", L"#3CB371", 0 },
    { L"mediumslateblue", L"#7B68EE", 0 }, { L"mediumspringgreen", L"#00FA9A", 0 },
    { L"mediumturquoise", L"#48D1CC", 0 }, { L"mediumvioletred", L"#C71585", 0 },
    { L"midnightblue", L"#191970", 0 }, { L"mintcream", L"#F5FFFA", 0 },
    { L"mistyrose", L"#FFE4E1", 0 }, { L"moccasin", L"#FFE4B5", 0 },
    { L"navajowhite", L"#FFDEAD", 0 }, { L"navy", L"#000080", 0 },
    { L"oldlace", L"#FDF5E6", 0 }, { L"olive", L"#808000", 0 },
    { L"olivedrab", L"#6B8E23", 0 }, { L"orange", L"#FFA500", 0 },
    { L"orangered", L"#FF4500", 0 }, { L"orchid", L"#DA70D6", 0 },
    { L"palegoldenrod", L"#EEE8AA", 0 }, { L"palegreen", L"#98FB98", 0 },
    { L"paleturquoise", L"#AFEEEE", 0 }, { L"palevioletred", L"#DB7093", 0 },
    { L"papayawhip", L"#FFEFD5", 0 }, { L"peachpuff", L"#FFDAB9", 0 },
    { L"peru", L"#CD853F", 0 }, { L"pink", L"#FFC0CB", 0 },
    { L"plum", L"#DDA0DD", 0 }, { L"powderblue", L"#B0E0E6", 0 },
    { L"purple", L"#800080", 0 }, { L"rebeccapurple", L"#663399", 0 },
    { L"red", L"#FF0000", 0 }, { L"rosybrown", L"#BC8F8F", 0 },
    { L"royalblue", L"#4169E1", 0 }, { L"saddlebrown", L"#8B4513", 0 },
    { L"salmon", L"#FA8072", 0 }, { L"sandybrown", L"#F4A460", 0 },
    { L"seagreen", L"#2E8B57", 0 }, { L"seashell", L"#FFF5EE", 0 },
    { L"sienna", L"#A0522D", 0 }, { L"silver", L"#C0C0C0", 0 },
    { L"skyblue", L"#87CEEB", 0 }, { L"slateblue", L"#6A5ACD", 0 },
    { L"slategray", L"#708090", 0 }, { L"slategrey", L"#708090", 0 },
    { L"snow", L"#FFFAFA", 0 }, { L"springgreen", L"#00FF7F", 0 },
    { L"steelblue", L"#4682B4", 0 }, { L"tan", L"#D2B48C", 0 },
    { L"teal", L"#008080", 0 }, { L"thistle", L"#D8BFD8", 0 },
    { L"tomato", L"#FF6347", 0 }, { L"turquoise", L"#40E0D0", 0 },
    { L"violet", L"#EE82EE", 0 }, { L"wheat", L"#F5DEB3", 0 },
    { L"white", L"#FFFFFF", 0 }, { L"whitesmoke", L"#F5F5F5", 0 },
    { L"yellow", L"#FFFF00", 0 }, { L"yellowgreen", L"#9ACD32", 0 },
};
static const int g_namedCount = (int)(sizeof(g_named) / sizeof(g_named[0]));

static COLORREF ParseHex(const wchar_t* hex) {
    int r = 0, g = 0, b = 0;
    if (hex[0] == L'#') hex++;
    swscanf(hex, L"%02x%02x%02x", &r, &g, &b);
    return RGB((BYTE)r, (BYTE)g, (BYTE)b);
}

static void InitColors() {
    for (int i = 0; i < g_namedCount; i++) g_named[i].rgb = ParseHex(g_named[i].hex);
}

static std::wstring HexStr(COLORREF c) {
    wchar_t buf[16];
    swprintf_s(buf, _countof(buf), L"#%02X%02X%02X", GetRValue(c), GetGValue(c), GetBValue(c));
    return std::wstring(buf);
}

static const wchar_t* FindName(COLORREF c) {
    for (int i = 0; i < g_namedCount; i++) if (g_named[i].rgb == c) return g_named[i].name;
    return nullptr;
}

// ---------------- 全局状态 ----------------
static HWND   g_hWnd = NULL;
static int    g_W = 0, g_H = 0;
static RECT   g_wheelRect, g_brightRect, g_previewRect, g_gridRect, g_sideRect;
static RECT   g_btnCopy, g_btnDel, g_btnClear, g_btnAdd;
static double g_hue = 0, g_sat = 0, g_val = 1;
static std::vector<COLORREF> g_selected;
static int    g_selIndex = -1;
static int    g_wheelSize = 0;
static HBITMAP g_hWheelBmp = NULL;
static HDC    g_hWheelDC = NULL;
static int    g_gridScroll = 0;
static int    g_sideScroll = 0;
static enum { DM_NONE, DM_WHEEL, DM_SLIDER } g_drag = DM_NONE;

// ---------------- 布局 ----------------
static void ComputeLayout(int W, int H) {
    g_W = W; g_H = H;
    const int sideW = 280;
    g_sideRect = { W - sideW, 0, W, H };
    int contentW = W - sideW;
    int wheel = min(contentW - 60, H - 220);
    wheel = max(120, min(wheel, 380));
    g_wheelRect = { 20, 20, 20 + wheel, 20 + wheel };
    int sliderW = 28;
    g_brightRect = { g_wheelRect.right + 16, 20, g_wheelRect.right + 16 + sliderW, 20 + wheel };
    g_previewRect = { g_brightRect.right + 16, 20, contentW - 20, 20 + 90 };
    g_btnAdd = { g_brightRect.right + 16, g_previewRect.bottom + 10, contentW - 20, g_previewRect.bottom + 10 + 32 };
    int gridTop = max(g_wheelRect.bottom + 24, g_btnAdd.bottom + 16);
    g_gridRect = { 20, gridTop, contentW - 20, H - 16 };

    const int bh = 30, bgap = 8;
    int y3 = g_sideRect.bottom - bh - 8;
    int y2 = y3 - bh - bgap;
    int y1 = y2 - bh - bgap;
    int bx = g_sideRect.left + 10, bw = g_sideRect.right - g_sideRect.left - 20;
    g_btnCopy  = { bx, y1, bx + bw, y1 + bh };
    g_btnDel   = { bx, y2, bx + bw, y2 + bh };
    g_btnClear = { bx, y3, bx + bw, y3 + bh };
}

// ---------------- 调色盘位图 ----------------
static void EnsureWheelBitmap(int size) {
    if (g_hWheelBmp && g_wheelSize == size) return;
    if (g_hWheelBmp) { DeleteObject(g_hWheelBmp); DeleteDC(g_hWheelDC); g_hWheelBmp = NULL; g_hWheelDC = NULL; }
    g_wheelSize = size;
    HDC hdc = GetDC(g_hWnd);
    g_hWheelDC = CreateCompatibleDC(hdc);
    ReleaseDC(g_hWnd, hdc);
    BITMAPINFOHEADER bi = { 0 };
    bi.biSize = sizeof(bi);
    bi.biWidth = size;
    bi.biHeight = -size;
    bi.biPlanes = 1;
    bi.biBitCount = 32;
    bi.biCompression = BI_RGB;
    void* p = NULL;
    g_hWheelBmp = CreateDIBSection(g_hWheelDC, (BITMAPINFO*)&bi, DIB_RGB_COLORS, &p, NULL, 0);
    SelectObject(g_hWheelDC, g_hWheelBmp);
    DWORD* px = (DWORD*)p;
    int cx = size / 2, cy = size / 2;
    double R = size / 2.0 - 1.0;
    for (int y = 0; y < size; y++) {
        for (int x = 0; x < size; x++) {
            double dx = x - cx, dy = y - cy;
            double dist = sqrt(dx * dx + dy * dy);
            DWORD col;
            if (dist <= R) {
                double ang = atan2(-dy, dx) * 180.0 / PI;
                double hue = fmod(ang, 360.0); if (hue < 0) hue += 360.0;
                double sat = min(1.0, dist / R);
                COLORREF c = HSVtoRGB(hue, sat, 1.0);
                col = ((DWORD)0xFF << 24) | ((DWORD)GetRValue(c) << 16) | ((DWORD)GetGValue(c) << 8) | (DWORD)GetBValue(c);
            } else {
                col = ((DWORD)0xFF << 24) | ((DWORD)0xF5 << 16) | ((DWORD)0xF5 << 8) | (DWORD)0xF5;
            }
            px[y * size + x] = col;
        }
    }
}

// ---------------- 剪贴板 ----------------
static void CopyText(HWND hwnd, const std::wstring& t) {
    if (t.empty()) return;
    if (!OpenClipboard(hwnd)) return;
    EmptyClipboard();
    HGLOBAL h = GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, (t.size() + 1) * sizeof(wchar_t));
    if (h) {
        wchar_t* p = (wchar_t*)GlobalLock(h);
        wcscpy(p, t.c_str());
        GlobalUnlock(h);
        SetClipboardData(CF_UNICODETEXT, h);
    }
    CloseClipboard();
}

static void AddColor(COLORREF c) {
    g_selected.push_back(c);
    g_selIndex = (int)g_selected.size() - 1;
    InvalidateRect(g_hWnd, NULL, FALSE);
}

static void CopyAll() {
    std::wstring all;
    for (size_t i = 0; i < g_selected.size(); i++) {
        all += HexStr(g_selected[i]);
        if (i + 1 < g_selected.size()) all += L"\n";
    }
    CopyText(g_hWnd, all);
}

static void DeleteSel() {
    if (g_selIndex >= 0 && g_selIndex < (int)g_selected.size()) {
        g_selected.erase(g_selected.begin() + g_selIndex);
        if (g_selIndex >= (int)g_selected.size()) g_selIndex = (int)g_selected.size() - 1;
        InvalidateRect(g_hWnd, NULL, FALSE);
    }
}

// ---------------- 绘制 ----------------
static void DrawButton(HDC hdc, RECT r, const wchar_t* label, COLORREF fill) {
    HBRUSH b = CreateSolidBrush(fill); FillRect(hdc, &r, b); DeleteObject(b);
    HPEN p = CreatePen(PS_SOLID, 1, fill); HPEN op = (HPEN)SelectObject(hdc, p);
    HBRUSH nb = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH ob = (HBRUSH)SelectObject(hdc, nb);
    Rectangle(hdc, r.left, r.top, r.right, r.bottom); SelectObject(hdc, ob); SelectObject(hdc, op); DeleteObject(p);
    SetTextColor(hdc, RGB(255, 255, 255));
    SetBkMode(hdc, TRANSPARENT);
    DrawTextW(hdc, label, -1, &r, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
}

static void DrawGrid(HDC hdc) {
    int gw = g_gridRect.right - g_gridRect.left;
    int cell = 30, gap = 5;
    int cols = max(1, (gw + gap) / (cell + gap));
    HRGN rgn = CreateRectRgn(g_gridRect.left, g_gridRect.top, g_gridRect.right, g_gridRect.bottom);
    SelectClipRgn(hdc, rgn);
    for (int i = 0; i < g_namedCount; i++) {
        int col = i % cols, row = i / cols;
        int x = g_gridRect.left + col * (cell + gap);
        int y = g_gridRect.top + row * (cell + gap) - g_gridScroll;
        if (y + cell < g_gridRect.top || y > g_gridRect.bottom) continue;
        HBRUSH b = CreateSolidBrush(g_named[i].rgb);
        RECT r = { x, y, x + cell, y + cell };
        FillRect(hdc, &r, b); DeleteObject(b);
        HPEN p = CreatePen(PS_SOLID, 1, RGB(210, 210, 215)); HPEN op = (HPEN)SelectObject(hdc, p);
        HBRUSH gbnull = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH ogb = (HBRUSH)SelectObject(hdc, gbnull);
        Rectangle(hdc, x, y, x + cell, y + cell); SelectObject(hdc, ogb); SelectObject(hdc, op); DeleteObject(p);
    }
    SelectClipRgn(hdc, NULL); DeleteObject(rgn);
    int rows = (g_namedCount + cols - 1) / cols;
    int totalH = rows * (cell + gap);
    int maxScroll = max(0, (int)(totalH - (g_gridRect.bottom - g_gridRect.top)));
    if (g_gridScroll > maxScroll) g_gridScroll = maxScroll;
}

static void DrawSidebar(HDC hdc) {
    SetBkMode(hdc, TRANSPARENT);
    SetTextColor(hdc, RGB(40, 40, 45));
    RECT t = { g_sideRect.left + 12, 10, g_sideRect.right - 12, 34 };
    DrawTextW(hdc, L"已选色彩", -1, &t, DT_LEFT | DT_TOP);
    wchar_t cnt[32]; swprintf_s(cnt, _countof(cnt), L"共 %d 个（点击复制编号）", (int)g_selected.size());
    RECT c2 = { g_sideRect.left + 12, 34, g_sideRect.right - 12, 54 };
    DrawTextW(hdc, cnt, -1, &c2, DT_LEFT | DT_TOP);

    int itemH = 38, top = 58;
    int listBottom = g_btnCopy.top - 8;
    HRGN rgn = CreateRectRgn(g_sideRect.left, top, g_sideRect.right, listBottom);
    SelectClipRgn(hdc, rgn);
    for (size_t i = 0; i < g_selected.size(); i++) {
        int y = top + (int)i * itemH - g_sideScroll;
        if (y + itemH < top || y > listBottom) continue;
        COLORREF col = g_selected[i];
        RECT row = { g_sideRect.left + 10, y, g_sideRect.right - 10, y + itemH - 6 };
        if ((int)i == g_selIndex) {
            HBRUSH hb = CreateSolidBrush(RGB(225, 238, 255)); FillRect(hdc, &row, hb); DeleteObject(hb);
        }
        RECT sw = { g_sideRect.left + 14, y + 5, g_sideRect.left + 14 + 26, y + 5 + 26 };
        HBRUSH sb = CreateSolidBrush(col); FillRect(hdc, &sw, sb); DeleteObject(sb);
        HPEN sp = CreatePen(PS_SOLID, 1, RGB(200, 200, 205)); HPEN osp = (HPEN)SelectObject(hdc, sp);
        HBRUSH swb = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH oswb = (HBRUSH)SelectObject(hdc, swb);
        Rectangle(hdc, sw.left, sw.top, sw.right, sw.bottom); SelectObject(hdc, oswb); SelectObject(hdc, osp); DeleteObject(sp);
        SetTextColor(hdc, RGB(20, 20, 25));
        std::wstring hx = HexStr(col);
        RECT tr = { sw.right + 10, y + 4, g_sideRect.right - 10, y + 22 };
        DrawTextW(hdc, hx.c_str(), -1, &tr, DT_LEFT | DT_TOP);
        const wchar_t* nm = FindName(col);
        if (nm) {
            RECT nr = { sw.right + 10, y + 22, g_sideRect.right - 10, y + 38 };
            SetTextColor(hdc, RGB(120, 120, 130));
            DrawTextW(hdc, nm, -1, &nr, DT_LEFT | DT_TOP);
        }
    }
    SelectClipRgn(hdc, NULL); DeleteObject(rgn);

    DrawButton(hdc, g_btnCopy, L"复制全部", RGB(0, 120, 215));
    DrawButton(hdc, g_btnDel, L"删除选中", RGB(214, 110, 40));
    DrawButton(hdc, g_btnClear, L"清空", RGB(120, 120, 130));
}

static void Paint(HDC hdc) {
    RECT cr = { 0, 0, g_W, g_H };
    HBRUSH bg = CreateSolidBrush(RGB(245, 245, 247)); FillRect(hdc, &cr, bg); DeleteObject(bg);

    HBRUSH sbr = CreateSolidBrush(RGB(255, 255, 255)); FillRect(hdc, &g_sideRect, sbr); DeleteObject(sbr);
    HPEN pen = CreatePen(PS_SOLID, 1, RGB(220, 220, 225)); HPEN op = (HPEN)SelectObject(hdc, pen);
    MoveToEx(hdc, g_sideRect.left, 0, NULL); LineTo(hdc, g_sideRect.left, g_H);
    SelectObject(hdc, op); DeleteObject(pen);

    // 调色盘
    int ws = g_wheelRect.right - g_wheelRect.left;
    EnsureWheelBitmap(ws);
    BitBlt(hdc, g_wheelRect.left, g_wheelRect.top, ws, ws, g_hWheelDC, 0, 0, SRCCOPY);
    if (g_val < 0.999) {
        HDC td = CreateCompatibleDC(hdc);
        HBITMAP tb = CreateCompatibleBitmap(hdc, ws, ws);
        SelectObject(td, tb);
        RECT rr = { 0, 0, ws, ws }; FillRect(td, &rr, (HBRUSH)GetStockObject(BLACK_BRUSH));
        BLENDFUNCTION bf = { 0, 0, (BYTE)((1 - g_val) * 255), 0 };
        AlphaBlend(hdc, g_wheelRect.left, g_wheelRect.top, ws, ws, td, 0, 0, ws, ws, bf);
        DeleteObject(tb); DeleteDC(td);
    }
    HPEN wp = CreatePen(PS_SOLID, 2, RGB(200, 200, 205)); HPEN owp = (HPEN)SelectObject(hdc, wp);
    HBRUSH nb = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH ob = (HBRUSH)SelectObject(hdc, nb);
    int cx = g_wheelRect.left + ws / 2, cy = g_wheelRect.top + ws / 2;
    Ellipse(hdc, cx - ws / 2, cy - ws / 2, cx + ws / 2, cy + ws / 2);
    SelectObject(hdc, ob); SelectObject(hdc, owp); DeleteObject(wp);

    // 亮度滑条
    int bh = g_brightRect.bottom - g_brightRect.top;
    int bw = g_brightRect.right - g_brightRect.left;
    for (int y = 0; y < bh; y++) {
        double v = 1.0 - (double)y / (double)(bh - 1);
        COLORREF c = HSVtoRGB(g_hue, g_sat, v);
        HPEN lp = CreatePen(PS_SOLID, 1, c); HPEN olp = (HPEN)SelectObject(hdc, lp);
        MoveToEx(hdc, g_brightRect.left, g_brightRect.top + y, NULL);
        LineTo(hdc, g_brightRect.right, g_brightRect.top + y);
        SelectObject(hdc, olp); DeleteObject(lp);
    }
    HPEN sp = CreatePen(PS_SOLID, 1, RGB(200, 200, 205)); HPEN osp = (HPEN)SelectObject(hdc, sp);
    HBRUSH sbnull = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH osb = (HBRUSH)SelectObject(hdc, sbnull);
    Rectangle(hdc, g_brightRect.left, g_brightRect.top, g_brightRect.right, g_brightRect.bottom);
    SelectObject(hdc, osb); SelectObject(hdc, osp); DeleteObject(sp);
    int hy = g_brightRect.top + (int)((1.0 - g_val) * (bh - 1));
    HBRUSH hb2 = CreateSolidBrush(HSVtoRGB(g_hue, g_sat, g_val));
    HBRUSH ob2 = (HBRUSH)SelectObject(hdc, hb2);
    Rectangle(hdc, g_brightRect.left - 2, hy - 3, g_brightRect.right + 2, hy + 3);
    SelectObject(hdc, ob2); DeleteObject(hb2);

    // 当前色彩预览
    COLORREF cur = HSVtoRGB(g_hue, g_sat, g_val);
    HBRUSH pv = CreateSolidBrush(cur); FillRect(hdc, &g_previewRect, pv); DeleteObject(pv);
    HPEN pvp = CreatePen(PS_SOLID, 1, RGB(200, 200, 205)); HPEN opp = (HPEN)SelectObject(hdc, pvp);
    HBRUSH pbnull = (HBRUSH)GetStockObject(NULL_BRUSH); HBRUSH opb = (HBRUSH)SelectObject(hdc, pbnull);
    Rectangle(hdc, g_previewRect.left, g_previewRect.top, g_previewRect.right, g_previewRect.bottom);
    SelectObject(hdc, opb); SelectObject(hdc, opp); DeleteObject(pvp);
    SetBkMode(hdc, TRANSPARENT);
    int lum = GetRValue(cur) * 299 + GetGValue(cur) * 587 + GetBValue(cur) * 114;
    SetTextColor(hdc, lum > 140000 ? RGB(0, 0, 0) : RGB(255, 255, 255));
    RECT tr = g_previewRect; tr.left += 10; tr.top += 8;
    std::wstring hs = HexStr(cur);
    DrawTextW(hdc, hs.c_str(), -1, &tr, DT_LEFT | DT_TOP);
    const wchar_t* nm = FindName(cur);
    if (nm) { RECT nr = g_previewRect; nr.left += 10; nr.top += 34; DrawTextW(hdc, nm, -1, &nr, DT_LEFT | DT_TOP); }

    // 标题
    SetBkMode(hdc, TRANSPARENT);
    SetTextColor(hdc, RGB(40, 40, 45));
    RECT cap = { 20, g_gridRect.top - 20, g_gridRect.right, g_gridRect.top - 2 };
    DrawTextW(hdc, L"标准色彩（点击预览，按「添加到列表」加入）", -1, &cap, DT_LEFT | DT_TOP);

    DrawGrid(hdc);
    DrawSidebar(hdc);
    DrawButton(hdc, g_btnAdd, L"添加到列表", RGB(46, 160, 90));
}

// ---------------- 窗口过程 ----------------
static LRESULT CALLBACK WndProc(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_SIZE:
        ComputeLayout(LOWORD(l), HIWORD(l));
        InvalidateRect(h, NULL, FALSE);
        return 0;
    case WM_ERASEBKGND:
        return 1;
    case WM_PAINT: {
        PAINTSTRUCT ps; HDC hdc = BeginPaint(h, &ps);
        Paint(hdc);
        EndPaint(h, &ps);
        return 0;
    }
    case WM_LBUTTONDOWN: {
        int x = GET_X_LPARAM(l), y = GET_Y_LPARAM(l);
        POINT pt = { x, y };
        if (PtInRect(&g_btnAdd, pt)) { AddColor(HSVtoRGB(g_hue, g_sat, g_val)); return 0; }
        if (PtInRect(&g_btnCopy, pt)) { CopyAll(); return 0; }
        if (PtInRect(&g_btnDel, pt)) { DeleteSel(); return 0; }
        if (PtInRect(&g_btnClear, pt)) { g_selected.clear(); g_selIndex = -1; InvalidateRect(h, NULL, FALSE); return 0; }
        // 调色盘
        if (PtInRect(&g_wheelRect, pt)) {
            int cx = g_wheelRect.left + (g_wheelRect.right - g_wheelRect.left) / 2;
            int cy = g_wheelRect.top + (g_wheelRect.bottom - g_wheelRect.top) / 2;
            int R = (g_wheelRect.right - g_wheelRect.left) / 2;
            double dx = x - cx, dy = y - cy; double d = sqrt(dx * dx + dy * dy);
            if (d <= R) {
                double ang = atan2(-dy, dx) * 180.0 / PI;
                double hue = fmod(ang, 360.0); if (hue < 0) hue += 360.0;
                double sat = min(1.0, d / R);
                g_hue = hue; g_sat = sat; g_drag = DM_WHEEL; SetCapture(h);
                InvalidateRect(h, NULL, FALSE); return 0;
            }
        }
        // 亮度滑条
        if (PtInRect(&g_brightRect, pt)) {
            int bh = g_brightRect.bottom - g_brightRect.top;
            double v = 1.0 - (double)(y - g_brightRect.top) / (bh - 1);
            g_val = max(0.0, min(1.0, v)); g_drag = DM_SLIDER; SetCapture(h);
            InvalidateRect(h, NULL, FALSE); return 0;
        }
        // 标准色彩网格
        if (PtInRect(&g_gridRect, pt)) {
            int gw = g_gridRect.right - g_gridRect.left; int cell = 30, gap = 5;
            int cols = max(1, (gw + gap) / (cell + gap));
            int col = (x - g_gridRect.left) / (cell + gap);
            int row = (y - g_gridRect.top + g_gridScroll) / (cell + gap);
            int idx = row * cols + col;
            if (idx >= 0 && idx < g_namedCount) {
                int x0 = g_gridRect.left + col * (cell + gap);
                int y0 = g_gridRect.top + row * (cell + gap) - g_gridScroll;
                if (x >= x0 && x <= x0 + cell && y >= y0 && y <= y0 + cell) {
                    COLORREF c = g_named[idx].rgb;
                    RGBtoHSV(c, g_hue, g_sat, g_val);
                    InvalidateRect(h, NULL, FALSE);
                    return 0;
                }
            }
        }
        // 右侧列表
        if (PtInRect(&g_sideRect, pt) && x > g_sideRect.left + 4) {
            int itemH = 38, top = 58;
            int idx = (y - top + g_sideScroll) / itemH;
            if (idx >= 0 && idx < (int)g_selected.size()) {
                int ycheck = top + idx * itemH - g_sideScroll;
                if (y >= ycheck && y <= ycheck + itemH) {
                    g_selIndex = idx;
                    CopyText(h, HexStr(g_selected[idx]));
                    InvalidateRect(h, NULL, FALSE);
                    return 0;
                }
            }
        }
        return 0;
    }
    case WM_LBUTTONUP:
        if (g_drag == DM_WHEEL || g_drag == DM_SLIDER) {
            ReleaseCapture(); g_drag = DM_NONE;
        }
        return 0;
    case WM_MOUSEMOVE:
        if (g_drag == DM_WHEEL && (w & MK_LBUTTON)) {
            int x = GET_X_LPARAM(l), y = GET_Y_LPARAM(l);
            int cx = g_wheelRect.left + (g_wheelRect.right - g_wheelRect.left) / 2;
            int cy = g_wheelRect.top + (g_wheelRect.bottom - g_wheelRect.top) / 2;
            int R = (g_wheelRect.right - g_wheelRect.left) / 2;
            double dx = x - cx, dy = y - cy; double d = sqrt(dx * dx + dy * dy);
            if (d > R) d = R;
            double ang = atan2(-dy, dx) * 180.0 / PI;
            double hue = fmod(ang, 360.0); if (hue < 0) hue += 360.0;
            double sat = min(1.0, d / R);
            g_hue = hue; g_sat = sat; InvalidateRect(h, NULL, FALSE);
        } else if (g_drag == DM_SLIDER && (w & MK_LBUTTON)) {
            int y = GET_Y_LPARAM(l);
            int bh = g_brightRect.bottom - g_brightRect.top;
            double v = 1.0 - (double)(y - g_brightRect.top) / (bh - 1);
            g_val = max(0.0, min(1.0, v)); InvalidateRect(h, NULL, FALSE);
        }
        return 0;
    case WM_MOUSEWHEEL: {
        int delta = GET_WHEEL_DELTA_WPARAM(w);
        POINT pt; GetCursorPos(&pt); ScreenToClient(h, &pt);
        if (PtInRect(&g_gridRect, pt)) {
            int gw = g_gridRect.right - g_gridRect.left; int cell = 30, gap = 5;
            int cols = max(1, (gw + gap) / (cell + gap));
            int rows = (g_namedCount + cols - 1) / cols; int totalH = rows * (cell + gap);
            int maxS = max(0, (int)(totalH - (g_gridRect.bottom - g_gridRect.top)));
            g_gridScroll -= delta / 4;
            if (g_gridScroll < 0) g_gridScroll = 0; if (g_gridScroll > maxS) g_gridScroll = maxS;
            InvalidateRect(h, NULL, FALSE); return 0;
        }
        if (PtInRect(&g_sideRect, pt)) {
            int itemH = 38, visible = (g_btnCopy.top - 8 - 58) / itemH;
            int maxS = max(0, (int)g_selected.size() - visible);
            g_sideScroll -= delta / 4;
            if (g_sideScroll < 0) g_sideScroll = 0; if (g_sideScroll > maxS) g_sideScroll = maxS;
            InvalidateRect(h, NULL, FALSE); return 0;
        }
        return 0;
    }
    case WM_KEYDOWN:
        if (w == VK_DELETE) DeleteSel();
        return 0;
    case WM_DESTROY:
        if (g_hWheelBmp) { DeleteObject(g_hWheelBmp); DeleteDC(g_hWheelDC); }
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProc(h, m, w, l);
}

// ---------------- 入口 ----------------
int WINAPI wWinMain(HINSTANCE hInstance, HINSTANCE, LPWSTR, int nCmdShow) {
    SetProcessDPIAware();
    InitColors();
    WNDCLASSEXW wc = { sizeof(wc) };
    wc.lpfnWndProc = WndProc;
    wc.hInstance = hInstance;
    wc.lpszClassName = L"ColorChooseClass";
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    RegisterClassExW(&wc);

    g_hWnd = CreateWindowExW(
        0, L"ColorChooseClass", L"色彩选择器 Color Chooser",
        WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN,
        CW_USEDEFAULT, CW_USEDEFAULT, 900, 640,
        NULL, NULL, hInstance, NULL);
    ShowWindow(g_hWnd, nCmdShow);
    UpdateWindow(g_hWnd);

    MSG msg;
    while (GetMessage(&msg, NULL, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }
    return 0;
}
