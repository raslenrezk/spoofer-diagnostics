#include "hwdiag/native_api.h"
#include <cstdlib>
#include <iostream>
#include <string>
int main() {
    char* raw = hwdiag_collect_json();
    if (!raw) { std::cerr << "Native collector returned null.\n"; return EXIT_FAILURE; }
    const std::string json(raw);
    hwdiag_free_string(raw);
    if (json.find("\"source\":\"win32_native\"") == std::string::npos || json.find("\"logical_processor_count\":") == std::string::npos || json.find("\"volumes\":[") == std::string::npos) {
        std::cerr << "Native collector returned incomplete JSON: " << json << '\n'; return EXIT_FAILURE;
    }
    for (const char* forbidden : {"serial_number", "smbios_uuid", "mac_address", "pnp_instance_id"}) {
        if (json.find(forbidden) != std::string::npos) { std::cerr << "Unexpected identifier field: " << forbidden << '\n'; return EXIT_FAILURE; }
    }
    std::cout << json << '\n';
    return EXIT_SUCCESS;
}
