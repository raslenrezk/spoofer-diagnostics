#include "hwdiag/native_api.h"
#include <windows.h>
#include <algorithm>
#include <cstdlib>
#include <iomanip>
#include <sstream>
#include <string>
#include <vector>
#include <cwchar>

namespace {
std::string to_utf8(const std::wstring& value) {
    if (value.empty()) return {};
    const int count = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, value.data(), static_cast<int>(value.size()), nullptr, 0, nullptr, nullptr);
    if (count <= 0) return {};
    std::string result(static_cast<std::size_t>(count), '\0');
    if (WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, value.data(), static_cast<int>(value.size()), result.data(), count, nullptr, nullptr) != count) return {};
    return result;
}
std::string json_escape(const std::string& value) {
    std::ostringstream out;
    for (const char raw : value) {\n        const auto ch = static_cast<unsigned char>(raw);
        switch (ch) {
        case '"': out << "\\\""; break;
        case '\\': out << "\\\\"; break;
        case '\b': out << "\\b"; break;
        case '\f': out << "\\f"; break;
        case '\n': out << "\\n"; break;
        case '\r': out << "\\r"; break;
        case '\t': out << "\\t"; break;
        default:
            if (ch < 0x20) out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << static_cast<unsigned int>(ch) << std::dec;
            else out << static_cast<char>(ch);
        }
    }
    return out.str();
}
std::string collect() {
    SYSTEM_INFO info{};
    GetNativeSystemInfo(&info);
    MEMORYSTATUSEX memory{};
    memory.dwLength = sizeof(memory);
    const bool memory_ok = GlobalMemoryStatusEx(&memory) != FALSE;
    std::vector<std::string> volumes;
    const DWORD required = GetLogicalDriveStringsW(0, nullptr);
    if (required > 0 && required < 32768) {
        std::vector<wchar_t> buffer(static_cast<std::size_t>(required) + 1, L'\0');
        const DWORD written = GetLogicalDriveStringsW(static_cast<DWORD>(buffer.size()), buffer.data());
        if (written > 0 && written < buffer.size()) {
            for (const wchar_t* root = buffer.data(); *root; root += std::wcslen(root) + 1) {
                if (GetDriveTypeW(root) != DRIVE_FIXED) continue;
                ULARGE_INTEGER available{}, total{}, free_total{};
                if (!GetDiskFreeSpaceExW(root, &available, &total, &free_total)) continue;
                std::ostringstream item;
                item << "{\"root\":\"" << json_escape(to_utf8(root)) << "\",\"total_bytes\":" << total.QuadPart
                     << ",\"free_bytes\":" << free_total.QuadPart << ",\"available_bytes\":" << available.QuadPart << "}";
                volumes.push_back(item.str());
            }
        }
    }
    std::ostringstream out;
    out << "{\"schema_version\":1,\"source\":\"win32_native\",\"architecture\":" << info.wProcessorArchitecture
        << ",\"logical_processor_count\":" << info.dwNumberOfProcessors << ",\"page_size_bytes\":" << info.dwPageSize
        << ",\"physical_memory_bytes\":";
    if (memory_ok) out << memory.ullTotalPhys; else out << "null";
    out << ",\"available_physical_memory_bytes\":";
    if (memory_ok) out << memory.ullAvailPhys; else out << "null";
    out << ",\"volumes\":[";
    for (std::size_t i = 0; i < volumes.size(); ++i) { if (i) out << ','; out << volumes[i]; }
    out << "]}";
    return out.str();
}
}
extern "C" HWD_DIAG_API char* hwdiag_collect_json(void) {
    try {
        const std::string document = collect();
        auto* result = static_cast<char*>(std::malloc(document.size() + 1));
        if (!result) return nullptr;
        std::copy(document.begin(), document.end(), result);
        result[document.size()] = '\0';
        return result;
    } catch (...) { return nullptr; }
}
extern "C" HWD_DIAG_API void hwdiag_free_string(char* value) { std::free(value); }
