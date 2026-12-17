#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winsock.h>
#include <shellapi.h>

#define IDD_OSCAR_SETUP 101
#define IDC_SERVER_LIST 1001
#define IDC_BTN_SCAN    1002
#define IDC_STATUS      1003
#define IDC_EDIT_HOST   1004
#define IDC_EDIT_PORT   1005
#define IDC_BTN_TEST    1006
#define IDC_CHK_LAUNCH  1007

#define WM_SCAN_FOUND   (WM_APP + 1)
#define WM_SCAN_DONE    (WM_APP + 2)
#define WM_TEST_DONE    (WM_APP + 3)

#define PAYLOAD_MAGIC   "AIMOSCR1"
#define REG_AIM_SERVER  "Software\\America Online\\AOL Instant Messenger (TM)\\CurrentVersion\\Server"
#define REG_AIM_APPPATH "Software\\America Online\\AOL Instant Messenger (TM)\\CurrentVersion\\AppPath"
#define REG_APP_PATHS   "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\aim.exe"

typedef struct {
    char  magic[8];
    DWORD payload_offset;
    DWORD payload_size;
} PAYLOAD_TRAILER;

typedef struct {
    DWORD dwAddr;
    DWORD dwIndex;
    DWORD dwMask;
    DWORD dwBCastAddr;
    DWORD dwReasmSize;
    WORD  unused1;
    WORD  wType;
} MY_MIB_IPADDRROW;

typedef struct {
    DWORD            dwNumEntries;
    MY_MIB_IPADDRROW table[1];
} MY_MIB_IPADDRTABLE;

typedef DWORD (WINAPI *PFN_GetIpAddrTable)(MY_MIB_IPADDRTABLE *pIpAddrTable, ULONG *pdwSize, BOOL bOrder);

typedef struct {
    HWND hDlg;
    WORD port;
} SCAN_ARGS;

typedef struct {
    HWND hDlg;
    char host[256];
    WORD port;
} TEST_ARGS;

static HINSTANCE g_hInst = NULL;
static volatile LONG g_cancelScan = 0;
static HANDLE g_hScanThread = NULL;
static HANDLE g_hTestThread = NULL;
static int g_wsaReady = 0;

__attribute__((used))
void * __cdecl memset(void *dst, int c, size_t n) {
    unsigned char *p = (unsigned char *)dst;
    while (n--) *p++ = (unsigned char)c;
    return dst;
}

__attribute__((used))
void * __cdecl memcpy(void *dst, const void *src, size_t n) {
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    while (n--) *d++ = *s++;
    return dst;
}

static int my_memcmp(const void *a, const void *b, size_t n) {
    const unsigned char *pa = (const unsigned char *)a;
    const unsigned char *pb = (const unsigned char *)b;
    size_t i;
    for (i = 0; i < n; i++) {
        if (pa[i] != pb[i]) return (int)pa[i] - (int)pb[i];
    }
    return 0;
}

static int my_atoi(const char *s) {
    int val = 0;
    while (*s == ' ' || *s == '\t') s++;
    while (*s >= '0' && *s <= '9') {
        val = val * 10 + (*s - '0');
        s++;
    }
    return val;
}

static void trim_str(char *s) {
    int len = lstrlenA(s);
    int start = 0;
    int i;
    while (start < len && (s[start] == ' ' || s[start] == '\t' || s[start] == '\r' || s[start] == '\n')) {
        start++;
    }
    while (len > start && (s[len - 1] == ' ' || s[len - 1] == '\t' || s[len - 1] == '\r' || s[len - 1] == '\n')) {
        len--;
    }
    if (start > 0) {
        for (i = 0; i < len - start; i++) s[i] = s[start + i];
        s[len - start] = '\0';
    } else {
        s[len] = '\0';
    }
}

static void ip_to_str(DWORD ip_net_order, char *out) {
    unsigned char *b = (unsigned char *)&ip_net_order;
    wsprintfA(out, "%u.%u.%u.%u", (unsigned int)b[0], (unsigned int)b[1], (unsigned int)b[2], (unsigned int)b[3]);
}

static int is_usable_ipv4(DWORD ip_net_order) {
    unsigned char *b = (unsigned char *)&ip_net_order;
    if (b[0] == 0 || b[0] == 127) return 0;
    if (b[0] == 169 && b[1] == 254) return 0;
    if (b[0] >= 224) return 0;
    return 1;
}

static void add_unique_subnet(DWORD *bases, int *count, int max_count, DWORD ip_net_order) {
    DWORD ip_host = ntohl(ip_net_order);
    DWORD base = ip_host & 0xFFFFFF00UL;
    int i;
    if (!is_usable_ipv4(ip_net_order)) return;
    for (i = 0; i < *count; i++) {
        if (bases[i] == base) return;
    }
    if (*count < max_count) {
        bases[*count] = base;
        (*count)++;
    }
}

static int get_local_subnets(DWORD *bases, int max_count) {
    int count = 0;
    HMODULE hIpHlp;
    char hostname[256];
    struct hostent *he;
    int i;

    hIpHlp = LoadLibraryA("iphlpapi.dll");
    if (hIpHlp) {
        PFN_GetIpAddrTable pGetIpAddrTable = (PFN_GetIpAddrTable)(void *)GetProcAddress(hIpHlp, "GetIpAddrTable");
        if (pGetIpAddrTable) {
            ULONG sz = 0;
            if (pGetIpAddrTable(NULL, &sz, FALSE) == ERROR_INSUFFICIENT_BUFFER && sz > 0 && sz < 262144) {
                MY_MIB_IPADDRTABLE *tbl = (MY_MIB_IPADDRTABLE *)GlobalAlloc(GPTR, sz);
                if (tbl) {
                    if (pGetIpAddrTable(tbl, &sz, FALSE) == NO_ERROR) {
                        DWORD idx;
                        for (idx = 0; idx < tbl->dwNumEntries; idx++) {
                            add_unique_subnet(bases, &count, max_count, tbl->table[idx].dwAddr);
                        }
                    }
                    GlobalFree(tbl);
                }
            }
        }
        FreeLibrary(hIpHlp);
    }

    if (count == 0) {
        if (gethostname(hostname, sizeof(hostname) - 1) == 0) {
            hostname[sizeof(hostname) - 1] = '\0';
            he = gethostbyname(hostname);
            if (he && he->h_addrtype == AF_INET && he->h_length == 4 && he->h_addr_list) {
                for (i = 0; he->h_addr_list[i] != NULL; i++) {
                    DWORD ip_net = 0;
                    memcpy(&ip_net, he->h_addr_list[i], 4);
                    add_unique_subnet(bases, &count, max_count, ip_net);
                }
            }
        }
    }
    return count;
}

static int check_flap_banner(SOCKET s, DWORD timeout_ms) {
    char buf[16];
    int total = 0;
    DWORD start = GetTickCount();

    while (total < 10) {
        DWORD elapsed = GetTickCount() - start;
        DWORD rem;
        fd_set rfds;
        struct timeval tv;
        int rc;

        if (elapsed >= timeout_ms) break;
        rem = timeout_ms - elapsed;
        FD_ZERO(&rfds);
        FD_SET(s, &rfds);
        tv.tv_sec = (long)(rem / 1000);
        tv.tv_usec = (long)((rem % 1000) * 1000);
        rc = select(0, &rfds, NULL, NULL, &tv);
        if (rc <= 0) break;

        rc = recv(s, buf + total, 10 - total, 0);
        if (rc <= 0) break;
        total += rc;
    }

    if (total < 10) return 0;
    if ((unsigned char)buf[0] != 0x2A) return 0;
    if ((unsigned char)buf[1] != 0x01) return 0;
    if ((((unsigned int)(unsigned char)buf[4] << 8) | (unsigned int)(unsigned char)buf[5]) < 4) return 0;
    if (buf[6] != 0x00 || buf[7] != 0x00 || buf[8] != 0x00 || buf[9] != 0x01) return 0;
    return 1;
}

static int test_oscar_host(const char *host, WORD port) {
    unsigned long addr_net;
    struct sockaddr_in sa;
    SOCKET s;
    u_long nonblock = 1;
    fd_set wfds, efds;
    struct timeval tv;
    int rc;
    int ok = 0;

    if (!host || !host[0] || port == 0) return 0;

    addr_net = inet_addr(host);
    if (addr_net == INADDR_NONE) {
        struct hostent *he = gethostbyname(host);
        if (!he || he->h_addrtype != AF_INET || !he->h_addr_list || !he->h_addr_list[0]) {
            return 0;
        }
        memcpy(&addr_net, he->h_addr_list[0], 4);
    }

    s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) return 0;

    ioctlsocket(s, FIONBIO, &nonblock);
    memset(&sa, 0, sizeof(sa));
    sa.sin_family = AF_INET;
    sa.sin_port = htons(port);
    sa.sin_addr.s_addr = addr_net;

    rc = connect(s, (struct sockaddr *)&sa, sizeof(sa));
    if (rc == SOCKET_ERROR && WSAGetLastError() != WSAEWOULDBLOCK) {
        closesocket(s);
        return 0;
    }

    if (rc == 0) {
        ok = check_flap_banner(s, 700);
    } else {
        FD_ZERO(&wfds);
        FD_ZERO(&efds);
        FD_SET(s, &wfds);
        FD_SET(s, &efds);
        tv.tv_sec = 2;
        tv.tv_usec = 0;
        rc = select(0, NULL, &wfds, &efds, &tv);
        if (rc > 0 && FD_ISSET(s, &wfds) && !FD_ISSET(s, &efds)) {
            ok = check_flap_banner(s, 700);
        }
    }

    closesocket(s);
    return ok;
}

typedef void (*PFN_SCAN_FOUND_CB)(DWORD ip_net_order, void *ctx);

static int scan_lan_oscar(WORD port, int check_cancel, PFN_SCAN_FOUND_CB cb, void *ctx, int *out_subnets) {
    DWORD *bases;
    SOCKET *socks;
    DWORD *ips;
    unsigned char *seen;
    int *octs;
    int subnet_count;
    int found = 0;
    int s_idx;

    bases = (DWORD *)GlobalAlloc(GPTR, sizeof(DWORD) * 8);
    socks = (SOCKET *)GlobalAlloc(GPTR, sizeof(SOCKET) * 60);
    ips = (DWORD *)GlobalAlloc(GPTR, sizeof(DWORD) * 60);
    seen = (unsigned char *)GlobalAlloc(GPTR, 256);
    octs = (int *)GlobalAlloc(GPTR, sizeof(int) * 60);
    if (!bases || !socks || !ips || !seen || !octs) {
        if (bases) GlobalFree(bases);
        if (socks) GlobalFree(socks);
        if (ips) GlobalFree(ips);
        if (seen) GlobalFree(seen);
        if (octs) GlobalFree(octs);
        if (out_subnets) *out_subnets = 0;
        return 0;
    }

    subnet_count = get_local_subnets(bases, 8);
    if (out_subnets) *out_subnets = subnet_count;

    for (s_idx = 0; s_idx < subnet_count; s_idx++) {
        int pass;
        memset(seen, 0, 256);

        for (pass = 0; pass < 2; pass++) {
            int host_octet = 1;
            if (check_cancel && g_cancelScan) break;

            while (host_octet <= 254) {
                int batch = 0;
                int active = 0;
                int i;
                DWORD start_tick;

                if (check_cancel && g_cancelScan) break;

                for (i = 0; i < 60 && host_octet <= 254; i++, host_octet++) {
                    DWORD ip_net;
                    SOCKET s;
                    if (seen[host_octet]) continue;
                    ip_net = htonl(bases[s_idx] | (DWORD)host_octet);
                    s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
                    if (s != INVALID_SOCKET) {
                        u_long nonblock = 1;
                        struct sockaddr_in sa;
                        int rc;
                        ioctlsocket(s, FIONBIO, &nonblock);
                        memset(&sa, 0, sizeof(sa));
                        sa.sin_family = AF_INET;
                        sa.sin_port = htons(port);
                        sa.sin_addr.s_addr = ip_net;
                        rc = connect(s, (struct sockaddr *)&sa, sizeof(sa));
                        if (rc == 0 || (rc == SOCKET_ERROR && WSAGetLastError() == WSAEWOULDBLOCK)) {
                            socks[batch] = s;
                            ips[batch] = ip_net;
                            octs[batch] = host_octet;
                            batch++;
                            active++;
                        } else {
                            closesocket(s);
                        }
                    }
                }

                start_tick = GetTickCount();
                while (active > 0) {
                    DWORD elapsed = GetTickCount() - start_tick;
                    DWORD rem;
                    fd_set wfds, efds;
                    struct timeval tv;
                    int rc;

                    if (check_cancel && g_cancelScan) break;
                    if (elapsed >= 300) break;
                    rem = 300 - elapsed;

                    FD_ZERO(&wfds);
                    FD_ZERO(&efds);
                    for (i = 0; i < batch; i++) {
                        if (socks[i] != INVALID_SOCKET) {
                            FD_SET(socks[i], &wfds);
                            FD_SET(socks[i], &efds);
                        }
                    }
                    tv.tv_sec = 0;
                    tv.tv_usec = (long)(rem * 1000);
                    rc = select(0, NULL, &wfds, &efds, &tv);
                    if (rc <= 0) break;

                    for (i = 0; i < batch; i++) {
                        SOCKET s = socks[i];
                        if (s == INVALID_SOCKET) continue;
                        if (FD_ISSET(s, &wfds)) {
                            seen[octs[i]] = 1;
                            if (check_flap_banner(s, 500)) {
                                found++;
                                if (cb) cb(ips[i], ctx);
                            }
                            closesocket(s);
                            socks[i] = INVALID_SOCKET;
                            active--;
                        } else if (FD_ISSET(s, &efds)) {
                            seen[octs[i]] = 1;
                            closesocket(s);
                            socks[i] = INVALID_SOCKET;
                            active--;
                        }
                    }
                }

                for (i = 0; i < batch; i++) {
                    if (socks[i] != INVALID_SOCKET) {
                        closesocket(socks[i]);
                        socks[i] = INVALID_SOCKET;
                    }
                }
            }
        }
        if (check_cancel && g_cancelScan) break;
    }

    GlobalFree(bases);
    GlobalFree(socks);
    GlobalFree(ips);
    GlobalFree(seen);
    GlobalFree(octs);
    return found;
}

static void ui_scan_cb(DWORD ip_net_order, void *ctx) {
    HWND hDlg = (HWND)ctx;
    char *ip_buf = (char *)GlobalAlloc(GPTR, 32);
    if (!ip_buf) return;
    ip_to_str(ip_net_order, ip_buf);
    if (!PostMessageA(hDlg, WM_SCAN_FOUND, 0, (LPARAM)ip_buf)) {
        GlobalFree(ip_buf);
    }
}

static DWORD WINAPI ScanThreadProc(LPVOID param) {
    SCAN_ARGS *args = (SCAN_ARGS *)param;
    HWND hDlg = args->hDlg;
    WORD port = args->port;
    int subnets = 0;
    int found;

    GlobalFree(args);
    found = scan_lan_oscar(port, 1, ui_scan_cb, hDlg, &subnets);
    if (!g_cancelScan) {
        PostMessageA(hDlg, WM_SCAN_DONE, (WPARAM)found, (LPARAM)subnets);
    }
    return 0;
}

static DWORD WINAPI TestThreadProc(LPVOID param) {
    TEST_ARGS *args = (TEST_ARGS *)param;
    int ok = test_oscar_host(args->host, args->port);
    HWND hDlg = args->hDlg;
    GlobalFree(args);
    PostMessageA(hDlg, WM_TEST_DONE, (WPARAM)ok, 0);
    return 0;
}

static void read_reg_str(HKEY root, const char *subkey, const char *valname, char *out, DWORD out_sz) {
    HKEY hKey;
    DWORD type = 0;
    DWORD cb = out_sz;
    out[0] = '\0';
    if (RegOpenKeyExA(root, subkey, 0, KEY_READ, &hKey) == ERROR_SUCCESS) {
        if (RegQueryValueExA(hKey, valname, NULL, &type, (LPBYTE)out, &cb) == ERROR_SUCCESS) {
            out[out_sz - 1] = '\0';
        } else {
            out[0] = '\0';
        }
        RegCloseKey(hKey);
    }
}

static int write_aim_server_reg(const char *host, const char *port) {
    HKEY hKey = NULL;
    DWORD disp = 0;
    LONG rc;

    rc = RegCreateKeyExA(HKEY_CURRENT_USER, REG_AIM_SERVER, 0, NULL, REG_OPTION_NON_VOLATILE, KEY_WRITE, NULL, &hKey, &disp);
    if (rc != ERROR_SUCCESS) return 0;

    RegSetValueExA(hKey, "Host", 0, REG_SZ, (const BYTE *)host, lstrlenA(host) + 1);
    RegSetValueExA(hKey, "DefaultHost", 0, REG_SZ, (const BYTE *)host, lstrlenA(host) + 1);
    RegSetValueExA(hKey, "Port", 0, REG_SZ, (const BYTE *)port, lstrlenA(port) + 1);
    RegSetValueExA(hKey, "DefaultPort", 0, REG_SZ, (const BYTE *)port, lstrlenA(port) + 1);
    RegCloseKey(hKey);
    return 1;
}

static int get_aim_exe_path(char *out, DWORD out_sz) {
    read_reg_str(HKEY_CURRENT_USER, REG_AIM_APPPATH, NULL, out, out_sz);
    if (out[0] && GetFileAttributesA(out) != INVALID_FILE_ATTRIBUTES) return 1;
    read_reg_str(HKEY_LOCAL_MACHINE, REG_APP_PATHS, NULL, out, out_sz);
    if (out[0] && GetFileAttributesA(out) != INVALID_FILE_ATTRIBUTES) return 1;
    return 0;
}

static void wait_and_close_thread(HANDLE *phThread) {
    if (*phThread) {
        WaitForSingleObject(*phThread, 2500);
        CloseHandle(*phThread);
        *phThread = NULL;
    }
}

static void start_lan_scan(HWND hDlg) {
    char port_str[16];
    int port;
    SCAN_ARGS *args;

    if (g_hScanThread) {
        if (WaitForSingleObject(g_hScanThread, 0) == WAIT_TIMEOUT) {
            return;
        }
        CloseHandle(g_hScanThread);
        g_hScanThread = NULL;
    }

    GetDlgItemTextA(hDlg, IDC_EDIT_PORT, port_str, sizeof(port_str));
    trim_str(port_str);
    port = my_atoi(port_str);
    if (port < 1 || port > 65535) port = 5190;

    SendDlgItemMessageA(hDlg, IDC_SERVER_LIST, LB_RESETCONTENT, 0, 0);
    EnableWindow(GetDlgItem(hDlg, IDC_BTN_SCAN), FALSE);
    wsprintfA(port_str, "%d", port);
    {
        char msg[128];
        wsprintfA(msg, "Scanning local LAN on port %s...", port_str);
        SetDlgItemTextA(hDlg, IDC_STATUS, msg);
    }

    args = (SCAN_ARGS *)GlobalAlloc(GPTR, sizeof(SCAN_ARGS));
    if (!args) return;
    args->hDlg = hDlg;
    args->port = (WORD)port;
    g_cancelScan = 0;
    {
        DWORD tid = 0;
        g_hScanThread = CreateThread(NULL, 0, ScanThreadProc, args, 0, &tid);
        if (!g_hScanThread) {
            GlobalFree(args);
            EnableWindow(GetDlgItem(hDlg, IDC_BTN_SCAN), TRUE);
            SetDlgItemTextA(hDlg, IDC_STATUS, "Failed to start LAN scan.");
        }
    }
}

static INT_PTR CALLBACK OscarDlgProc(HWND hDlg, UINT msg, WPARAM wParam, LPARAM lParam) {
    switch (msg) {
    case WM_INITDIALOG: {
        char host[256];
        char port[16];
        HICON hIcon = LoadIconA(g_hInst, MAKEINTRESOURCEA(1));
        if (hIcon) {
            SendMessageA(hDlg, WM_SETICON, ICON_BIG, (LPARAM)hIcon);
            SendMessageA(hDlg, WM_SETICON, ICON_SMALL, (LPARAM)hIcon);
        }

        read_reg_str(HKEY_CURRENT_USER, REG_AIM_SERVER, "Host", host, sizeof(host));
        read_reg_str(HKEY_CURRENT_USER, REG_AIM_SERVER, "Port", port, sizeof(port));
        if (!host[0]) lstrcpyA(host, "login.oscar.aol.com");
        if (!port[0]) lstrcpyA(port, "5190");

        SetDlgItemTextA(hDlg, IDC_EDIT_HOST, host);
        SetDlgItemTextA(hDlg, IDC_EDIT_PORT, port);
        CheckDlgButton(hDlg, IDC_CHK_LAUNCH, lParam ? BST_CHECKED : BST_UNCHECKED);

        start_lan_scan(hDlg);
        return TRUE;
    }

    case WM_SCAN_FOUND: {
        char *ip_buf = (char *)lParam;
        if (ip_buf) {
            LRESULT idx = SendDlgItemMessageA(hDlg, IDC_SERVER_LIST, LB_ADDSTRING, 0, (LPARAM)ip_buf);
            if (idx == 0) {
                char cur_host[256];
                GetDlgItemTextA(hDlg, IDC_EDIT_HOST, cur_host, sizeof(cur_host));
                trim_str(cur_host);
                if (!cur_host[0] || lstrcmpiA(cur_host, "login.oscar.aol.com") == 0) {
                    SendDlgItemMessageA(hDlg, IDC_SERVER_LIST, LB_SETCURSEL, 0, 0);
                    SetDlgItemTextA(hDlg, IDC_EDIT_HOST, ip_buf);
                }
            }
            GlobalFree(ip_buf);
        }
        return TRUE;
    }

    case WM_SCAN_DONE: {
        int found = (int)wParam;
        int subnets = (int)lParam;
        char status[160];
        EnableWindow(GetDlgItem(hDlg, IDC_BTN_SCAN), TRUE);
        if (subnets == 0) {
            lstrcpyA(status, "No active LAN subnet detected. Enter server host/IP manually.");
        } else if (found == 0) {
            wsprintfA(status, "Scan complete (%d LAN subnet%s): no OSCAR server found. Enter host/IP manually.",
                      subnets, subnets == 1 ? "" : "s");
        } else {
            wsprintfA(status, "Found %d OSCAR server%s on your LAN. Select one or edit below.",
                      found, found == 1 ? "" : "s");
        }
        SetDlgItemTextA(hDlg, IDC_STATUS, status);
        return TRUE;
    }

    case WM_TEST_DONE: {
        int ok = (int)wParam;
        EnableWindow(GetDlgItem(hDlg, IDC_BTN_TEST), TRUE);
        if (ok) {
            SetDlgItemTextA(hDlg, IDC_STATUS, "Connected! Valid OSCAR/FLAP server detected.");
        } else {
            SetDlgItemTextA(hDlg, IDC_STATUS, "Connection failed or host is not an OSCAR server.");
        }
        return TRUE;
    }

    case WM_COMMAND:
        switch (LOWORD(wParam)) {
        case IDC_SERVER_LIST:
            if (HIWORD(wParam) == LBN_SELCHANGE || HIWORD(wParam) == LBN_DBLCLK) {
                LRESULT sel = SendDlgItemMessageA(hDlg, IDC_SERVER_LIST, LB_GETCURSEL, 0, 0);
                if (sel != LB_ERR) {
                    char ip[64];
                    if (SendDlgItemMessageA(hDlg, IDC_SERVER_LIST, LB_GETTEXT, (WPARAM)sel, (LPARAM)ip) != LB_ERR) {
                        SetDlgItemTextA(hDlg, IDC_EDIT_HOST, ip);
                    }
                }
            }
            return TRUE;

        case IDC_BTN_SCAN:
            start_lan_scan(hDlg);
            return TRUE;

        case IDC_BTN_TEST: {
            char host[256];
            char port_str[16];
            int port;
            TEST_ARGS *targs;

            if (g_hTestThread) {
                if (WaitForSingleObject(g_hTestThread, 0) == WAIT_TIMEOUT) return TRUE;
                CloseHandle(g_hTestThread);
                g_hTestThread = NULL;
            }

            GetDlgItemTextA(hDlg, IDC_EDIT_HOST, host, sizeof(host));
            GetDlgItemTextA(hDlg, IDC_EDIT_PORT, port_str, sizeof(port_str));
            trim_str(host);
            trim_str(port_str);
            port = my_atoi(port_str);
            if (!host[0] || port < 1 || port > 65535) {
                SetDlgItemTextA(hDlg, IDC_STATUS, "Enter a valid host/IP and port (1-65535) first.");
                return TRUE;
            }

            targs = (TEST_ARGS *)GlobalAlloc(GPTR, sizeof(TEST_ARGS));
            if (!targs) return TRUE;
            targs->hDlg = hDlg;
            lstrcpynA(targs->host, host, sizeof(targs->host));
            targs->port = (WORD)port;

            EnableWindow(GetDlgItem(hDlg, IDC_BTN_TEST), FALSE);
            SetDlgItemTextA(hDlg, IDC_STATUS, "Testing OSCAR connection...");
            {
                DWORD tid = 0;
                g_hTestThread = CreateThread(NULL, 0, TestThreadProc, targs, 0, &tid);
                if (!g_hTestThread) {
                    GlobalFree(targs);
                    EnableWindow(GetDlgItem(hDlg, IDC_BTN_TEST), TRUE);
                    SetDlgItemTextA(hDlg, IDC_STATUS, "Failed to start connection test.");
                }
            }
            return TRUE;
        }

        case IDOK: {
            char host[256];
            char port_str[16];
            int port;
            char aim_path[MAX_PATH];

            GetDlgItemTextA(hDlg, IDC_EDIT_HOST, host, sizeof(host));
            GetDlgItemTextA(hDlg, IDC_EDIT_PORT, port_str, sizeof(port_str));
            trim_str(host);
            trim_str(port_str);
            port = my_atoi(port_str);

            if (!host[0]) {
                MessageBoxA(hDlg, "Please enter an OSCAR server hostname or IP address.", "OSCAR Server Setup", MB_OK | MB_ICONWARNING);
                return TRUE;
            }
            if (port < 1 || port > 65535) {
                MessageBoxA(hDlg, "Please enter a valid port number between 1 and 65535.", "OSCAR Server Setup", MB_OK | MB_ICONWARNING);
                return TRUE;
            }
            wsprintfA(port_str, "%d", port);

            if (!write_aim_server_reg(host, port_str)) {
                MessageBoxA(hDlg, "Failed to write server settings to the registry.", "OSCAR Server Setup", MB_OK | MB_ICONERROR);
                return TRUE;
            }

            if (IsDlgButtonChecked(hDlg, IDC_CHK_LAUNCH) == BST_CHECKED) {
                HWND hAim = FindWindowA("AIM_CSignOnWnd", NULL);
                if (hAim) {
                    PostMessageA(hAim, WM_CLOSE, 0, 0);
                    Sleep(400);
                }
                if (get_aim_exe_path(aim_path, sizeof(aim_path))) {
                    STARTUPINFOA si;
                    PROCESS_INFORMATION pi;
                    char workdir[MAX_PATH];
                    int i, last_slash = -1;
                    memset(&si, 0, sizeof(si));
                    si.cb = sizeof(si);
                    memset(&pi, 0, sizeof(pi));
                    lstrcpynA(workdir, aim_path, sizeof(workdir));
                    for (i = 0; workdir[i]; i++) {
                        if (workdir[i] == '\\') last_slash = i;
                    }
                    if (last_slash > 0) workdir[last_slash] = '\0';
                    if (CreateProcessA(aim_path, NULL, NULL, NULL, FALSE, 0, NULL, last_slash > 0 ? workdir : NULL, &si, &pi)) {
                        CloseHandle(pi.hThread);
                        CloseHandle(pi.hProcess);
                    }
                }
            }

            g_cancelScan = 1;
            wait_and_close_thread(&g_hScanThread);
            wait_and_close_thread(&g_hTestThread);
            EndDialog(hDlg, IDOK);
            return TRUE;
        }

        case IDCANCEL:
            g_cancelScan = 1;
            wait_and_close_thread(&g_hScanThread);
            wait_and_close_thread(&g_hTestThread);
            EndDialog(hDlg, IDCANCEL);
            return TRUE;
        }
        break;

    case WM_CLOSE:
        g_cancelScan = 1;
        wait_and_close_thread(&g_hScanThread);
        wait_and_close_thread(&g_hTestThread);
        EndDialog(hDlg, IDCANCEL);
        return TRUE;
    }
    return FALSE;
}

static int extract_embedded_installer(const char *dest_path) {
    char self_path[MAX_PATH];
    HANDLE hSelf = INVALID_HANDLE_VALUE;
    HANDLE hOut = INVALID_HANDLE_VALUE;
    PAYLOAD_TRAILER tr;
    DWORD nr = 0, nw = 0;
    BYTE *buf = NULL;
    DWORD rem;
    int ok = 0;

    if (!GetModuleFileNameA(NULL, self_path, MAX_PATH)) return 0;
    hSelf = CreateFileA(self_path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hSelf == INVALID_HANDLE_VALUE) return 0;

    if (SetFilePointer(hSelf, -(LONG)sizeof(tr), NULL, FILE_END) == INVALID_SET_FILE_POINTER) goto cleanup;
    if (!ReadFile(hSelf, &tr, sizeof(tr), &nr, NULL) || nr != sizeof(tr)) goto cleanup;
    if (my_memcmp(tr.magic, PAYLOAD_MAGIC, 8) != 0 || tr.payload_size == 0) goto cleanup;

    if (SetFilePointer(hSelf, (LONG)tr.payload_offset, NULL, FILE_BEGIN) == INVALID_SET_FILE_POINTER) goto cleanup;
    hOut = CreateFileA(dest_path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hOut == INVALID_HANDLE_VALUE) goto cleanup;

    buf = (BYTE *)GlobalAlloc(GPTR, 32768);
    if (!buf) goto cleanup;

    rem = tr.payload_size;
    while (rem > 0) {
        DWORD chunk = rem > 32768 ? 32768 : rem;
        if (!ReadFile(hSelf, buf, chunk, &nr, NULL) || nr != chunk) goto cleanup;
        if (!WriteFile(hOut, buf, chunk, &nw, NULL) || nw != chunk) goto cleanup;
        rem -= chunk;
    }
    ok = 1;

cleanup:
    if (buf) GlobalFree(buf);
    if (hOut != INVALID_HANDLE_VALUE) CloseHandle(hOut);
    if (hSelf != INVALID_HANDLE_VALUE) CloseHandle(hSelf);
    if (!ok) DeleteFileA(dest_path);
    return ok;
}

static void delete_file_retry(const char *path) {
    int i;
    for (i = 0; i < 10; i++) {
        if (DeleteFileA(path)) return;
        Sleep(200);
    }
}

static DWORD run_inner_installer(const char *inner_path, const char *raw_args) {
    DWORD ver = GetVersion();
    DWORD major = (ver & 0xFF);
    DWORD exit_code = 1;

    if (major >= 6) {
        SHELLEXECUTEINFOA sei;
        memset(&sei, 0, sizeof(sei));
        sei.cbSize = sizeof(sei);
        sei.fMask = SEE_MASK_NOCLOSEPROCESS;
        sei.lpVerb = "runas";
        sei.lpFile = inner_path;
        sei.lpParameters = (raw_args && raw_args[0]) ? raw_args : NULL;
        sei.nShow = SW_SHOWNORMAL;
        if (!ShellExecuteExA(&sei)) {
            return 1;
        }
        if (sei.hProcess) {
            WaitForSingleObject(sei.hProcess, INFINITE);
            GetExitCodeProcess(sei.hProcess, &exit_code);
            CloseHandle(sei.hProcess);
        }
    } else {
        STARTUPINFOA si;
        PROCESS_INFORMATION pi;
        char *cmd = (char *)GlobalAlloc(GPTR, MAX_PATH + lstrlenA(raw_args ? raw_args : "") + 16);
        if (!cmd) return 1;
        if (raw_args && raw_args[0]) {
            wsprintfA(cmd, "\"%s\" %s", inner_path, raw_args);
        } else {
            wsprintfA(cmd, "\"%s\"", inner_path);
        }
        memset(&si, 0, sizeof(si));
        si.cb = sizeof(si);
        memset(&pi, 0, sizeof(pi));
        if (CreateProcessA(inner_path, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
            WaitForSingleObject(pi.hProcess, INFINITE);
            GetExitCodeProcess(pi.hProcess, &exit_code);
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
        }
        GlobalFree(cmd);
    }
    return exit_code;
}

static const char *skip_argv0(const char *cmd) {
    if (!cmd) return "";
    while (*cmd == ' ' || *cmd == '\t') cmd++;
    if (*cmd == '"') {
        cmd++;
        while (*cmd && *cmd != '"') cmd++;
        if (*cmd == '"') cmd++;
    } else {
        while (*cmd && *cmd != ' ' && *cmd != '\t') cmd++;
    }
    while (*cmd == ' ' || *cmd == '\t') cmd++;
    return cmd;
}

static int next_token(const char **p, char *out, int out_sz) {
    const char *s = *p;
    int idx = 0;
    while (*s == ' ' || *s == '\t') s++;
    if (!*s) { *p = s; out[0] = '\0'; return 0; }
    if (*s == '"') {
        s++;
        while (*s && *s != '"' && idx + 1 < out_sz) out[idx++] = *s++;
        if (*s == '"') s++;
    } else {
        while (*s && *s != ' ' && *s != '\t' && idx + 1 < out_sz) out[idx++] = *s++;
    }
    out[idx] = '\0';
    *p = s;
    return 1;
}

typedef struct {
    HANDLE hFile;
    WORD   port;
} FILE_SCAN_CTX;

static void file_scan_cb(DWORD ip_net_order, void *ctx) {
    FILE_SCAN_CTX *fc = (FILE_SCAN_CTX *)ctx;
    char ip[32];
    char line[64];
    DWORD nw = 0;
    ip_to_str(ip_net_order, ip);
    wsprintfA(line, "%s:%u\r\n", ip, (unsigned int)fc->port);
    WriteFile(fc->hFile, line, lstrlenA(line), &nw, NULL);
}

void __stdcall WinMainCRTStartup(void) {
    WSADATA wsa;
    const char *raw_args;
    const char *cur;
    char tok1[260], tok2[260], tok3[260];
    DWORD exit_code = 0;

    g_hInst = GetModuleHandleA(NULL);
    if (WSAStartup(0x0101, &wsa) == 0) {
        g_wsaReady = 1;
    }

    raw_args = skip_argv0(GetCommandLineA());
    cur = raw_args;
    tok1[0] = tok2[0] = tok3[0] = '\0';
    next_token(&cur, tok1, sizeof(tok1));

    if (lstrcmpiA(tok1, "/config") == 0 || lstrcmpiA(tok1, "--config-only") == 0) {
        DialogBoxParamA(g_hInst, MAKEINTRESOURCEA(IDD_OSCAR_SETUP), NULL, OscarDlgProc, 0);
    } else if (lstrcmpiA(tok1, "--scan-test") == 0) {
        int port = 5190;
        if (next_token(&cur, tok2, sizeof(tok2))) port = my_atoi(tok2);
        if (next_token(&cur, tok3, sizeof(tok3))) {
            HANDLE hOut = CreateFileA(tok3, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
            if (hOut != INVALID_HANDLE_VALUE) {
                FILE_SCAN_CTX fc;
                int subnets = 0;
                fc.hFile = hOut;
                fc.port = (WORD)(port > 0 && port <= 65535 ? port : 5190);
                scan_lan_oscar(fc.port, 0, file_scan_cb, &fc, &subnets);
                CloseHandle(hOut);
            }
        }
    } else if (lstrcmpiA(tok1, "--probe-test") == 0) {
        char out_path[260];
        out_path[0] = '\0';
        if (next_token(&cur, tok2, sizeof(tok2)) &&
            next_token(&cur, tok3, sizeof(tok3)) &&
            next_token(&cur, out_path, sizeof(out_path))) {
            int port = my_atoi(tok3);
            int ok = test_oscar_host(tok2, (WORD)(port > 0 && port <= 65535 ? port : 5190));
            HANDLE hOut = CreateFileA(out_path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
            if (hOut != INVALID_HANDLE_VALUE) {
                const char *res = ok ? "OK\r\n" : "FAIL\r\n";
                DWORD nw = 0;
                WriteFile(hOut, res, lstrlenA(res), &nw, NULL);
                CloseHandle(hOut);
            }
        }
    } else {
        char temp_dir[MAX_PATH];
        char inner_path[MAX_PATH];
        int has_switch = (tok1[0] == '/' || tok1[0] == '-');

        if (!GetTempPathA(MAX_PATH - 32, temp_dir)) {
            MessageBoxA(NULL, "Failed to locate temporary directory.", "AIM Setup", MB_OK | MB_ICONERROR);
            exit_code = 1;
            goto done;
        }
        wsprintfA(inner_path, "%saim596089_inner.exe", temp_dir);

        if (!extract_embedded_installer(inner_path)) {
            MessageBoxA(NULL, "Failed to extract embedded AIM installer payload.", "AIM Setup", MB_OK | MB_ICONERROR);
            exit_code = 1;
            goto done;
        }

        exit_code = run_inner_installer(inner_path, raw_args);
        delete_file_retry(inner_path);

        if (!has_switch && exit_code == 0) {
            char aim_path[MAX_PATH];
            if (get_aim_exe_path(aim_path, sizeof(aim_path))) {
                DialogBoxParamA(g_hInst, MAKEINTRESOURCEA(IDD_OSCAR_SETUP), NULL, OscarDlgProc, 1);
            }
        }
    }

done:
    if (g_wsaReady) WSACleanup();
    ExitProcess(exit_code);
}
