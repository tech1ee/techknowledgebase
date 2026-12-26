---
title: "Android boot: from trusted firmware to the first usable screen"
aliases:
  - "Загрузка Android: от кнопки питания до Launcher"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
lang: en
status: reviewed
cs-foundations:
  - secure-boot
  - process-model
  - init-system
  - runtime-startup
  - service-lifecycle
related:
  - "[[android-architecture]]"
  - "[[android-kernel-extensions]]"
  - "[[android-binder-ipc]]"
  - "[[android-activitythread-internals]]"
  - "[[android-app-startup-performance]]"
  - "[[android-process-memory]]"
  - "[[android-art-runtime]]"
prerequisites:
  - "[[android-architecture]]"
  - "[[os-processes-threads]]"
primary_sources:
  - title: "Bootloader overview"
    url: "https://source.android.com/docs/core/architecture/bootloader"
    accessed: 2026-11-06
  - title: "Verified Boot"
    url: "https://source.android.com/docs/security/features/verifiedboot"
    accessed: 2026-11-06
  - title: "Android init README"
    url: "https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/README.md"
    accessed: 2026-11-06
tags:
  - topic/android
  - topic/boot
  - topic/internals
  - type/deep-dive
  - level/advanced
reading_time: 17
difficulty: 8
---

# Android boot: from trusted firmware to the first usable screen

A phone does not become “ready” at one universal instant. The bootloader can hand control to the kernel while encrypted user data is still unavailable; `init` can start native services before the Android framework is ready; a launcher can draw its first frame while background work continues. These are different milestones with different owners.

This chapter follows a modern Android device from reset through verified boot, Linux startup, `init`, Zygote, `system_server`, and the home interface. It also explains how A/B updates affect the path and how to investigate slow startup without treating a vendor-specific timeline as a platform guarantee. The sequence below is a conceptual route: exact boot stages, partitions, service order, and signals depend on hardware, Android release, build configuration, and device policy.

**Prerequisites:** process and kernel basics, plus [[android-architecture]] and [[android-art-runtime]]. For the distinction between device boot and the first launch of one app, see [[android-app-startup-performance]].

## The big picture

The useful first model is not a stopwatch sequence. It is a chain of trust followed by a set of increasingly capable execution environments:

```mermaid
flowchart LR
  Reset[Power or reset] --> Verify[Bootloader and AVB<br/>choose mode and verify]
  Verify --> Kernel[Linux kernel<br/>initialize and start userspace]
  Kernel --> Init[Android init<br/>first stage, SELinux, second stage]
  Init --> Native[Native services<br/>and service managers]
  Native --> Zygote[Zygote<br/>runtime and process launcher]
  Zygote --> Server[system_server<br/>framework services]
  Server --> Home[System UI<br/>and home activity]
```

The diagram compresses asynchronous work and device-specific branches. Some services start in parallel; storage, radios, graphics, and user profiles have their own readiness conditions. The labels name responsibilities, not a byte-for-byte trace for every release.

The user-visible scenario to keep in mind: after a security update, the phone shows a boot animation for longer than usual. Is it waiting for the new slot to pass its boot test? Is `init` retrying a service? Is `system_server` still starting services? Or has the home screen appeared while an app is doing its own cold start? “It is still booting” is a symptom, not yet an explanation.

## 1. Reset, trusted firmware, and bootloader

### There is no single universal bootloader ladder

After reset, a small immutable or hardware-protected boot stage begins executing. SoC vendors and device makers may have several firmware stages that initialize memory, authenticate the next stage, and establish the environment needed to load Android. Names such as Boot ROM, PBL, SPL, SBL, ABL, LK, and U-Boot occur on particular platforms; they are not a required Android-wide sequence. Do not infer that every Qualcomm, MediaTek, Samsung, or Pixel device follows one brand-to-stage mapping.

The bootloader’s responsibilities commonly include choosing a boot mode and slot, loading the kernel and required boot images, passing hardware and boot configuration, and participating in Android Verified Boot. The platform overview documents the integration contract, but the actual early firmware implementation is usually device-specific. See the [Android bootloader overview](https://source.android.com/docs/core/architecture/bootloader).

### Verified Boot checks the chain that will execute

Verified Boot establishes a chain of trust from a device-specific root of trust through the bootloader to verified Android software. Android Verified Boot (AVB) uses signed metadata (commonly `vbmeta`) to describe images and chained partitions. The bootloader checks the metadata and images according to device policy; verified partition data can then be checked as it is read. Rollback protection helps reject versions below security floors recorded by the device.

This is integrity and version policy, not a claim that the chain examines every user document, application request, or external accessory. APK signing and package verification are related security topics but are not interchangeable with the bootloader’s image verification.

`dm-verity` supports integrity verification for verified block devices at read time. A mismatch can cause an integrity error and, depending on policy and device configuration, may make the system unusable or trigger recovery behavior. This is not a guarantee that every single-bit storage fault causes one identical visible outcome. The [Verified Boot overview](https://source.android.com/docs/security/features/verifiedboot) describes the trust and rollback model; the [AVB project README](https://android.googlesource.com/platform/external/avb/+/refs/heads/main/README.md) documents metadata and rollback-index implementation details.

The bootloader’s lock state and the verified key affect the user-visible boot state. In the common AVB model, a locked device using the built-in trust key can report green; a locked device using a user-configured root can report yellow; and an unlocked device can report orange. Verification failures can report red or enter a recovery path. The exact screen and recovery behavior are device and policy details. Unlocking is a security-sensitive state transition, not a harmless developer preference. Follow the device’s documented unlock/relock procedure and never change verification settings on a device you do not own or administer.

### Boot images, slots, and boot modes

The loader does not necessarily load one monolithic “Android image.” The images and partitions involved depend on device launch version, partition layout, and boot-image header version. A device may use `boot`, `vendor_boot`, `init_boot`, `vbmeta`, dynamic partitions, recovery-related images, and other components. Header versions define how boot image contents and associated data are represented; a specific partition list is not universal. The [boot image header documentation](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) is the right reference when building or inspecting images.

A boot mode also changes what runs. Normal boot aims to start Android userspace. Recovery and bootloader/fastboot modes are separate environments with distinct tools and trust assumptions. `fastbootd` is a userspace fastboot implementation and should not be confused with the bootloader’s own fastboot interface. Details vary by release and device.

### A/B and Virtual A/B updates

On devices that implement A/B updates, the system can update an inactive slot while the current system remains usable. The boot-control mechanism tracks which slot is active, bootable, and successful. The bootloader attempts the newly selected slot; if it does not become marked successful under the device’s policy, the device can fall back to a previously bootable slot. This is why “an OTA wrote successfully” and “the new OS booted successfully” are separate conditions.

Virtual A/B uses snapshots and copy-on-write mechanisms so devices can update logical partitions without keeping a full duplicate set of all system data. After a successful boot, snapshot changes can be merged into the base partitions. A snapshot merge is an update-storage lifecycle, not a second operating-system boot. Snapshot size, compression, merge duration, and rollback details depend on the implementation and configuration. Read the [A/B update guide](https://source.android.com/docs/core/ota/ab) and [Virtual A/B overview](https://source.android.com/docs/core/ota/virtual_ab) for the supported behavior; do not apply their assumptions to a device that does not advertise the corresponding update model.

## 2. The Linux kernel and early userspace

### Kernel startup hands control to PID 1

After the bootloader loads the kernel and passes the required hardware description and boot configuration, the Linux kernel initializes core subsystems, memory management, scheduling, and drivers needed to reach userspace. Exact ordering is architecture- and build-dependent. Android’s common-kernel and GKI approach aims to provide a common kernel base and a stable Kernel Module Interface for vendor modules; it does not mean every Android device runs an identical kernel binary or module set. See the [Android kernel overview](https://source.android.com/docs/core/architecture/kernel) and [GKI project](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image).

The kernel mounts or prepares the initial userspace environment and starts Android’s `init` as PID 1. Android does not use systemd as its normal init system. Its init implementation and configuration files are part of AOSP, with product and vendor configuration layered in. The [AOSP init README](https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/README.md) documents the init language and boot stages.

### First-stage init, SELinux, and second-stage init

Modern Android boot commonly divides `init` into first-stage init, SELinux setup, and second-stage init. First-stage work establishes the minimum environment needed to find and mount partitions containing the rest of the system. SELinux policy is then established before the full userspace proceeds. Second-stage init parses configuration, sets properties, responds to event and property triggers, and starts services.

The exact fstab entries, mount strategy, ramdisk arrangement, device nodes, and policy handoff are device/build-specific. The diagram is not a promise that every release mounts the same partitions at the same point. Android’s init source routes through stage-specific entry points, and the README explains the documented boot sequence.

Android init files use a small declarative language. They define `on` actions with event or property triggers and `service` declarations with options that control how a process is launched and managed. A trigger such as `early-init` identifies a stage event; a property trigger waits for a named property to have a value. This is not a shell script that runs each line once from top to bottom. Services can have restart behavior, class membership, user/group identity, capabilities, and SELinux context. Read the exact init documentation before modifying a device build; a syntax-valid action can still be ordered incorrectly or violate a security boundary.

Properties carry configuration and state between platform components. They are not automatically a durable application database or an authorization mechanism. `sys.boot_completed=1` is a useful signal that the framework has reached a boot-complete milestone, but it does not prove that every app, radio, user profile, or optional service is idle and ready for every task.

### Native services and service managers

Early userspace starts native daemons and Binder-related context managers. A service manager helps processes discover and communicate with registered Binder services. Different Binder contexts and hardware service arrangements exist; avoid reducing Android service discovery to “one manager starts everything.”

Init’s job is to launch and supervise processes according to configuration. Service managers provide IPC registration and lookup. Binder transports requests between processes. These responsibilities interact but are not synonyms. This connects to [[android-binder-ipc]] and [[android-kernel-extensions]].

## 3. Zygote and `system_server`

### Zygote prepares the Android runtime

Init launches Zygote using the runtime’s `app_process` entry point and device-specific arguments. Zygote initializes ART, performs configured preload work, creates its local command socket, and waits for process-start requests. The preload set may include classes, resources, and libraries; exact contents vary by release/build and can change for startup or memory reasons.

Zygote is not a template process whose mutable Java objects are shared among apps. It forks child processes. Unchanged memory pages may remain physically shared through copy-on-write, while modified pages diverge. This can reduce duplicate work, but it does not guarantee a fixed memory saving or remove per-process initialization. Android may have separate Zygote instances for different ABIs, and optional mechanisms such as an unspecialized app process pool are configuration- and release-dependent. See the [Zygote overview](https://source.android.com/docs/core/runtime/zygote) and [[android-art-runtime]].

The request to fork a new process arrives through Zygote’s local Unix-domain socket protocol. That choice is specific to the Zygote process-launch interface; it does not mean Zygote or Android avoids Binder elsewhere. Once a child is forked and specialized for its role, app processes initialize their own application state and can then use Binder to talk to system services.

### `system_server` starts framework services

Zygote starts `system_server` as a privileged framework process. `SystemServer` creates and registers many Android framework services, including services needed early for package, activity, power, and user management. Other platform services are hosted elsewhere; not every framework API is implemented by one `system_server` object.

The exact startup graph changes over time. The current AOSP `SystemServer.java` source groups initialization into bootstrap, core, other, and APEX service phases; older Android releases and vendor builds may differ. Within those phases, dependencies matter: some services must exist before later services can register, while some work is deliberately deferred or performed asynchronously. The source code is evidence for that AOSP revision, not a contract that every OEM device follows the same line-by-line order. See the [AOSP SystemServer source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/java/com/android/server/SystemServer.java).

System services announce boot phases and may react to storage, package scans, user unlock, network state, or other dependencies. “`system_server` process exists” therefore does not mean “all services are ready.” A system-server failure can trigger recovery behavior, watchdog action, or restart depending on where and how it fails. It is inaccurate to promise that every failure simply restarts all apps or always causes the same reboot.

## 4. Home screen, boot completion, and readiness

The package and activity-management systems eventually make launchable activities available, and the configured home activity can be started. But a visible launcher, the end of a boot animation, `sys.boot_completed=1`, completion of an app’s own first launch, and full availability of every subsystem are distinct events.

For example, a device can show the home screen while package optimization, media scanning, account sync, or app initialization continues in the background. Conversely, a lock screen may be visible before credential-encrypted user data is unlocked. With file-based encryption, credential-encrypted (CE) storage is available only after the user unlocks, while device-encrypted (DE) storage is available during Direct Boot. Apps that must act before unlock need a deliberate Direct-Boot-aware design; see the [Direct Boot guide](https://developer.android.com/privacy-and-security/direct-boot) and [file-based encryption documentation](https://source.android.com/docs/security/features/encryption/file-based). A broadcast receiver for `BOOT_COMPLETED` should not be used as a promise that an arbitrary service is ready or that a long job will finish uninterrupted. See [[android-app-components]] for process lifetime and background-work contracts.

Keep **device boot** separate from **application startup**. Cold, warm, and hot app launches describe how much of that app’s process and UI state already exists. A cold launch can happen hours after the device booted; restarting the device does not make every later app launch a “device boot.” Use [[android-app-startup-performance]] for app launch measurement and the official [boot-time optimization guide](https://source.android.com/docs/core/perf/boot-times) for system boot performance.

## Follow a slow boot by ownership boundary

Imagine the phone takes longer to show the home screen after an update. Start by defining the endpoint: power-on to lock screen, power-on to launcher first frame, or power-on to a particular app’s usable state. Each is a different metric.

Then investigate in order, recording timestamps rather than relying on memory:

1. **Bootloader and verification:** Did the device select the expected mode and slot? Did verified boot report a state or error? Do not unlock or flash a production user’s device to “see what happens.”
2. **Kernel and storage:** Did the kernel reach userspace? Are required partitions mounted? Are there driver, I/O, or filesystem errors in available logs?
3. **Init:** Which service or property trigger is still pending? Is init repeatedly restarting a failed service? Check the device’s init configuration and logs rather than assuming a universal `init.rc` order.
4. **Zygote and ART:** Did Zygote start? Is preload or runtime work unusually expensive for this build? Device and profile differences matter.
5. **`system_server`:** Which framework service phase or dependency is taking time? Use traces and platform logs where permitted; one long service may delay later readiness signals.
6. **Home/app:** Has the launcher drawn? Is the remaining delay actually the first frame of one application, an account unlock, or user data becoming available?

On a device you own and are authorized to inspect, `adb shell getprop sys.boot_completed` can report the framework boot-complete property, and `adb shell logcat -b all -d` can retrieve available logs. Availability and detail vary with user/debuggable build, access policy, buffer retention, and Android version. Android’s boot-time documentation describes platform timing and tracing approaches; do not assume engineering-build-only facilities exist on a retail phone. Diagnostic outputs are observations, not stable application APIs.

When comparing two boots, keep the device, build, update state, storage state, temperature, user profile, and endpoint consistent. A single duration does not identify a bottleneck. Use traces or event timestamps to distinguish a slow flash/read path from service initialization and first-frame work.

## A/B update as a state machine, not magic rollback

```mermaid
flowchart LR
  Running[Current successful slot A] --> Write[OTA writes inactive slot B]
  Write --> Select[Boot control selects B]
  Select --> Try[Bootloader verifies and tries B]
  Try -->|Android reaches success policy| Mark[Mark B successful]
  Mark --> Merge[Virtual A/B snapshot can merge]
  Try -->|Boot fails or attempts exhaust| Fallback[Return to prior bootable slot A]
```

This is a simplified model. Not every device uses A/B or Virtual A/B, and exact retry limits, success marking, snapshot merge, and rollback triggers are implementation details. The key lesson is that update installation, boot attempt, and successful completion are separate states. A progress bar at 100 percent proves only that a stage of the update reached its endpoint.

## Common mistakes and their correction

| Mistake | Better explanation |
|---|---|
| “Every Android phone boots through PBL, SBL1, ABL, then Linux in this exact order.” | Early stages and their names are SoC/device specific; Android documents interfaces and expectations rather than one universal firmware ladder. |
| “AVB signs every APK when the phone starts.” | AVB verifies boot images and partition metadata; application package signing and package management are separate mechanisms. |
| “A/B means every device stores two full operating systems.” | Traditional A/B uses slot-based partitions; Virtual A/B uses snapshots/copy-on-write for logical partitions, with merge and storage behavior dependent on implementation. |
| “Zygote shares one live object heap across all apps.” | Zygote forks child processes; only unchanged memory pages may remain shared through copy-on-write. |
| “Zygote uses a socket, so Android does not use Binder.” | The socket is the process-launch protocol; framework and hardware services commonly use Binder for IPC. |
| “Launcher shown means all boot work is finished.” | UI visibility, boot-complete property, user unlock, subsystem readiness, and app readiness are distinct milestones. |
| “A cold app launch is a cold device boot.” | App launch temperature describes that app’s process/state, not whether the operating system just rebooted. |
| “A SystemServer crash always has one outcome.” | Recovery depends on the failure and build; watchdog, restart, and reboot behavior must be established from the actual device/release. |

The original file also contained exact boot-time estimates, memory savings, percentage claims, vendor-to-stage mappings, and version tables without reproducible scope. They have been removed rather than repeated as universal Android facts. A useful measurement must name its device, build, workload, start/end signals, and method.

## Check your model

1. **The boot animation stopped, but the home screen has not appeared.** Which owners might still be working? Distinguish kernel/init, Zygote, `system_server`, graphics, and home-activity startup; do not conclude from animation alone.
2. **Zygote starts app processes over a local socket. Does that contradict Binder-based system services?** No. These are different interfaces for different relationships.
3. **An OTA writes successfully, but the new slot fails to boot. What is the relevant distinction?** Update application is not boot success; slot metadata and retry/fallback policy determine whether the prior bootable slot can be selected.
4. **`sys.boot_completed` is `1`, but a user’s app cannot access its encrypted data. Is that impossible?** No. Framework boot completion and credential-encrypted user unlock are different conditions.
5. **A new app opens slowly after the phone has been on all day. Is that a slow device boot?** No. Measure app startup separately.

## Further reading

- [[android-architecture]] — platform boundaries and the relationship among framework, services, Binder, HAL, and kernel.
- [[android-app-components]] — application entry points, lifecycle, process death, and background work.
- [[android-binder-ipc]] — Binder contracts, threading, identity, and transaction behavior.
- [[android-kernel-extensions]] — Android Common Kernel, drivers, GKI, and vendor modules.
- [[android-art-runtime]] — ART execution, class loading, and runtime behavior.
- [[android-app-startup-performance]] — cold/warm/hot app launches and first-frame measurements.

## Primary references

- [Android bootloader overview](https://source.android.com/docs/core/architecture/bootloader)
- [Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot)
- [AVB project documentation](https://android.googlesource.com/platform/external/avb/+/refs/heads/main/README.md)
- [Lock and unlock the bootloader](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking)
- [A/B system updates](https://source.android.com/docs/core/ota/ab)
- [Virtual A/B](https://source.android.com/docs/core/ota/virtual_ab)
- [Boot image header](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)
- [Android kernel](https://source.android.com/docs/core/architecture/kernel)
- [Generic Kernel Image](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image)
- [Optimize boot times](https://source.android.com/docs/core/perf/boot-times)
- [Android Runtime](https://source.android.com/docs/core/runtime)
- [Zygote](https://source.android.com/docs/core/runtime/zygote)
- [App launch time](https://developer.android.com/topic/performance/issues/launch-time)
- [Direct Boot](https://developer.android.com/privacy-and-security/direct-boot)
- [File-based encryption](https://source.android.com/docs/security/features/encryption/file-based)
- [AOSP init README](https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/README.md)
- [AOSP init entry point](https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/main.cpp)
- [AOSP Zygote initialization](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/com/android/internal/os/ZygoteInit.java)
- [AOSP SystemServer initialization](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/java/com/android/server/SystemServer.java)
