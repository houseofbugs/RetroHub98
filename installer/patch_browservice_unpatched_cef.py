#!/usr/bin/env python3
"""
Patch ttalvitie/browservice source to build cleanly against OFFICIAL UNPATCHED
Spotify CEF windows64 binary distributions (Chromium 156+ / always current!).

Replaces the only two patched-CEF hooks in Browservice:
  1. src/clipboard.cpp -> native Win32 UTF-8/UTF-16 clipboard (with in-memory fallback)
  2. src/browser_font_render_mode.cpp -> no-op (uses Chromium's native Windows font rendering)
"""

import os
import sys

NEW_CLIPBOARD_CPP = r"""#include "clipboard.hpp"
#include <mutex>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

namespace browservice {

namespace {
std::mutex g_clipMutex;
string g_fallbackClip;
}

void copyToClipboard(string str) {
	std::lock_guard<std::mutex> lock(g_clipMutex);
	g_fallbackClip = str;
#ifdef _WIN32
	if (OpenClipboard(nullptr)) {
		EmptyClipboard();
		int wlen = MultiByteToWideChar(CP_UTF8, 0, str.c_str(), -1, nullptr, 0);
		if (wlen > 0) {
			HGLOBAL hMem = GlobalAlloc(GMEM_MOVEABLE, static_cast<size_t>(wlen) * sizeof(wchar_t));
			if (hMem) {
				wchar_t* dst = static_cast<wchar_t*>(GlobalLock(hMem));
				if (dst) {
					MultiByteToWideChar(CP_UTF8, 0, str.c_str(), -1, dst, wlen);
					GlobalUnlock(hMem);
					if (!SetClipboardData(CF_UNICODETEXT, hMem)) {
						GlobalFree(hMem);
					}
				} else {
					GlobalFree(hMem);
				}
			}
		}
		CloseClipboard();
	}
#endif
}

string pasteFromClipboard() {
	std::lock_guard<std::mutex> lock(g_clipMutex);
#ifdef _WIN32
	if (OpenClipboard(nullptr)) {
		HANDLE hData = GetClipboardData(CF_UNICODETEXT);
		if (hData) {
			const wchar_t* wsrc = static_cast<const wchar_t*>(GlobalLock(hData));
			if (wsrc) {
				int ulen = WideCharToMultiByte(CP_UTF8, 0, wsrc, -1, nullptr, 0, nullptr, nullptr);
				string out;
				if (ulen > 1) {
					out.resize(static_cast<size_t>(ulen - 1));
					WideCharToMultiByte(CP_UTF8, 0, wsrc, -1, &out[0], ulen, nullptr, nullptr);
				}
				GlobalUnlock(hData);
				CloseClipboard();
				g_fallbackClip = out;
				return out;
			}
		}
		CloseClipboard();
	}
#endif
	return g_fallbackClip;
}

}
"""

NEW_FONT_MODE_CPP = r"""#include "browser_font_render_mode.hpp"

namespace browservice {

void initBrowserFontRenderMode(BrowserFontRenderMode mode) {
    // Official unpatched CEF build: use Chromium's native Windows DirectWrite/ClearType rendering.
    (void)mode;
}

vector<pair<BrowserFontRenderMode, string>> listBrowserFontRenderModes() {
    return {
        {BrowserFontRenderMode::NoAntiAliasing, "no-antialiasing"},
        {BrowserFontRenderMode::AntiAliasing, "antialiasing"},
        {BrowserFontRenderMode::AntiAliasingSubpixelRGB, "antialiasing-subpixel-rgb"},
        {BrowserFontRenderMode::AntiAliasingSubpixelBGR, "antialiasing-subpixel-bgr"},
        {BrowserFontRenderMode::AntiAliasingSubpixelVRGB, "antialiasing-subpixel-vrgb"},
        {BrowserFontRenderMode::AntiAliasingSubpixelVBGR, "antialiasing-subpixel-vbgr"},
        {BrowserFontRenderMode::System, "system"}
    };
}

string getBrowserFontRenderModeDescription() {
    return
        "'system' (native Chromium rendering; unpatched CEF build keeps CLI compatibility for all modes)";
}

}
"""


def main():
    if len(sys.argv) != 2:
        print("Usage: python patch_browservice_unpatched_cef.py <browservice_repo_dir>", file=sys.stderr)
        sys.exit(1)

    repo = os.path.abspath(sys.argv[1])
    clip_path = os.path.join(repo, "src", "clipboard.cpp")
    font_path = os.path.join(repo, "src", "browser_font_render_mode.cpp")

    for p in (clip_path, font_path):
        if not os.path.isfile(p):
            raise FileNotFoundError(f"Expected Browservice source file not found: {p}")

    with open(clip_path, "w", encoding="utf-8") as f:
        f.write(NEW_CLIPBOARD_CPP)
    with open(font_path, "w", encoding="utf-8") as f:
        f.write(NEW_FONT_MODE_CPP)

    print("Patched Browservice cleanly for official unpatched Spotify CEF:")
    print(f"  - {clip_path}")
    print(f"  - {font_path}")


if __name__ == "__main__":
    main()
