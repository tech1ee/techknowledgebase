import Foundation
import Virtualization

// Configuration validation only. Never constructs or starts a VZVirtualMachine.
@main
struct ConfigurationLab {
    static func main() throws {
        let kernel = URL(fileURLWithPath: CommandLine.arguments[1])
        let minimumCPU = VZVirtualMachineConfiguration.minimumAllowedCPUCount
        let maximumCPU = VZVirtualMachineConfiguration.maximumAllowedCPUCount
        let minimumMemory = VZVirtualMachineConfiguration.minimumAllowedMemorySize
        let maximumMemory = VZVirtualMachineConfiguration.maximumAllowedMemorySize
        let configuration = VZVirtualMachineConfiguration()
        configuration.bootLoader = VZLinuxBootLoader(kernelURL: kernel)
        configuration.cpuCount = minimumCPU
        configuration.memorySize = minimumMemory
        var assertions = [String]()
        func check(_ valid: Bool, _ description: String) throws {
            if !valid { throw NSError(domain: "OwnedConfigurationLab", code: 1,
                                      userInfo: [NSLocalizedDescriptionKey: description]) }
            assertions.append(description)
        }
        func validationError() -> [String: Any]? {
            do { try configuration.validate(); return nil }
            catch {
                let problem = error as NSError
                return ["domain": problem.domain, "code": problem.code,
                        "description": problem.localizedDescription]
            }
        }
        try check(minimumCPU > 0 && maximumCPU >= minimumCPU, "framework CPU bounds ordered")
        try check(minimumMemory > 0 && maximumMemory >= minimumMemory, "framework memory bounds ordered")
        let withoutEntitlement = CommandLine.arguments.contains("--without-entitlement")
        let baselineError = validationError()
        var errors = [String: Any]()
        if withoutEntitlement {
            try check(baselineError != nil, "configuration without virtualization entitlement refused")
            errors["withoutEntitlement"] = baselineError
        } else {
            try check(baselineError == nil, "entitled baseline configuration validates")
            configuration.cpuCount = 0
            let zeroCPU = validationError()
            try check(zeroCPU != nil, "zero virtual CPUs refused")
            errors["zeroCPU"] = zeroCPU
            configuration.cpuCount = maximumCPU + 1
            let excessCPU = validationError()
            try check(excessCPU != nil, "above framework CPU maximum refused")
            errors["excessCPU"] = excessCPU
            configuration.cpuCount = minimumCPU
            configuration.memorySize = 0
            let zeroMemory = validationError()
            try check(zeroMemory != nil, "zero guest memory refused")
            errors["zeroMemory"] = zeroMemory
            configuration.memorySize = minimumMemory + 1
            let unalignedMemory = validationError()
            try check(unalignedMemory != nil, "non-MiB guest memory refused")
            errors["unalignedMemory"] = unalignedMemory
            configuration.memorySize = minimumMemory
            configuration.bootLoader = nil
            let noLoader = validationError()
            try check(noLoader != nil, "missing boot loader refused")
            errors["noLoader"] = noLoader
            configuration.bootLoader = VZLinuxBootLoader(kernelURL: kernel)
            try check(validationError() == nil, "restored baseline validates again")
            try check(configuration.storageDevices.isEmpty && configuration.networkDevices.isEmpty,
                      "no disk or network device attached")
        }
        let output: [String: Any] = ["checks": assertions.count, "assertions": assertions,
            "errors": errors, "limits": ["minimumCPU": minimumCPU, "maximumCPU": maximumCPU,
                "minimumMemory": minimumMemory, "maximumMemory": maximumMemory],
            "scope": "Configuration validation only. Placeholder kernel is not boot-tested; no VM constructed, memory allocated to a guest, disk/network attached or VM started."]
        let data = try JSONSerialization.data(withJSONObject: output, options: [.prettyPrinted, .sortedKeys])
        print(String(decoding: data, as: UTF8.self))
    }
}
