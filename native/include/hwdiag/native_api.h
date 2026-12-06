#pragma once
#ifdef _WIN32
  #ifdef HWD_DIAG_NATIVE_EXPORTS
    #define HWD_DIAG_API __declspec(dllexport)
  #else
    #define HWD_DIAG_API __declspec(dllimport)
  #endif
#else
  #define HWD_DIAG_API
#endif
#ifdef __cplusplus
extern "C" {
#endif
// Returns a newly allocated UTF-8 JSON document. Release it with hwdiag_free_string.
// Only non-unique system facts are returned; no serials, UUIDs, MACs or PnP IDs.
HWD_DIAG_API char* hwdiag_collect_json(void);
HWD_DIAG_API void hwdiag_free_string(char* value);
#ifdef __cplusplus
}
#endif
