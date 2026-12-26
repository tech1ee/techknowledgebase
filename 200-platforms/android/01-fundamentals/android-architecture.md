---
title: "Android architecture: from an app call to hardware"
aliases:
  - "Android архитектура"
created: 2025-12-17
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
lang: en
status: reviewed
cs-foundations:
  - mobile-platform-architecture
  - process-isolation
  - ipc-mechanisms
  - runtime-compilation
  - device-abstraction
related:
  - "[[android-overview]]"
  - "[[android-app-components]]"
  - "[[android-binder-ipc]]"
  - "[[android-art-runtime]]"
  - "[[android-boot-process]]"
  - "[[os-processes-threads]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[android-app-components]]"
primary_sources:
  - title: "Android platform architecture"
    url: "https://source.android.com/docs/core/architecture"
    accessed: 2026-11-06
  - title: "Binder overview"
    url: "https://source.android.com/docs/core/architecture/ipc/binder-overview"
    accessed: 2026-11-06
  - title: "App sandbox"
    url: "https://source.android.com/docs/security/app-sandbox"
    accessed: 2026-11-06
tags:
  - topic/android
  - topic/platform-architecture
  - type/deep-dive
  - level/intermediate
---

# Android Architecture: From an App Call to Hardware

Android is easiest to understand as a set of cooperating boundaries, not as a single “mobile stack” and not as a ranking of layers where every request passes through every box. A screen tap may stay inside one app process. A request for camera access crosses into a system service and eventually a hardware-facing implementation. A network request to your own server crosses the app’s networking library, the kernel’s network stack, and the network, but ordinarily does not pass through a device HAL.

This chapter builds a concrete mental model for those differences. We will follow a camera preview request through the platform, then compare it with an app-to-server request. Along the way we will connect the Android framework, system services, Binder, the HAL, the Linux kernel, ART, Zygote, process isolation, and memory pressure. The goal is to help you predict which boundary owns a behavior, where to investigate a failure, and what an app can safely assume.

**Prerequisites:** basic familiarity with processes, threads, APIs, and the app components introduced in [[android-app-components]]. For the language and runtime comparison, see [[bytecode-virtual-machines]], [[interpretation-jit]], and [[android-art-runtime]].

## A request crosses only the boundaries it needs

Suppose a shipping app opens a camera to scan a package label. Its Activity asks the camera API for a device. The API checks the caller and coordinates with a camera service. That service communicates with a camera provider implementation. The provider reaches a vendor-specific HAL, which uses kernel drivers and device-specific code to control the sensor. Captured frames travel back through the same ownership boundaries in the opposite direction. The app sees a supported API; it does not directly program the sensor registers.

Now compare an app that fetches a quote from its company’s HTTPS service. It uses an HTTP library, name resolution and socket APIs, then the kernel routes packets through the network interface. A vendor driver may operate that interface, but the request does not become a camera, audio, or other device HAL call merely because hardware carries the bits. “Android layer” is not a synonym for “every request passes through it.”

```mermaid
flowchart LR
  subgraph Camera[Hardware-facing request: scan a label]
    App[App process: camera API] -->|framework and Binder IPC| Service[Camera system service]
    Service -->|Binder interface| HAL[Camera provider and HAL]
    HAL --> Driver[Kernel driver]
    Driver --> Sensor[Camera sensor]
  end
  subgraph Network[Network request: fetch a quote]
    Client[App process: HTTPS client] --> Socket[Kernel socket and network stack]
    Socket --> Interface[Network interface]
    Interface --> Backend[Remote service]
  end
```

The arrows show a useful conceptual route, not a promise that every Android release, device, camera mode, and frame uses one fixed process or one synchronous call chain. Implementations can include queues, shared buffers, callbacks, hardware acceleration, and multiple vendor processes. The framework contracts are more stable than a particular device’s internal wiring. For the public platform overview, start with the [Android platform architecture documentation](https://source.android.com/docs/core/architecture).

## The layers and what each one owns

A practical architecture model has several layers. The names are useful because they identify ownership, but they are not a guarantee that a given function crosses all layers.

### Applications and framework APIs

An app is packaged code plus resources and declared components. Its process runs app code alongside framework classes from the Android runtime and framework libraries. Activities, services, broadcast receivers, and content providers are entry points or interaction contracts; they are not, by definition, separate operating-system processes. Components in one app commonly share a process, and an app can request additional processes for selected components. Process and component are different concepts: a component describes an app-level role and lifecycle, while a process is an OS execution and isolation unit. See [[android-app-components]] and [[android-process-memory]].

Framework APIs give apps a versioned, documented way to ask for platform capabilities. The API may validate arguments and permissions locally, consult a service, select an implementation, or combine several mechanisms. An API call’s name alone does not tell you whether it performs IPC, blocks, schedules work, or touches hardware; consult the relevant API contract and trace the actual operation when that distinction matters.

### System services and `system_server`

Many cross-app or device-wide capabilities are coordinated by system services. Services such as activity management, package management, and camera management maintain policy or shared state that cannot safely be owned independently by every app. A client-side framework object often acts as a convenient proxy to a service. Binder is a common IPC mechanism for that boundary.

Do not treat “the Android framework” and “`system_server`” as interchangeable labels. Framework libraries are used in app processes as well as system processes. `system_server` hosts many important Java system services, but not every platform service lives there, and not every framework method makes a remote call. An ordinary local object call and a Binder transaction have different costs, failure modes, identities, and threading behavior.

### Android Runtime and Zygote

Apps commonly execute DEX bytecode on ART (Android Runtime). Runtime implementation details have changed over Android releases and vary by device and execution profile. ART can combine interpretation, just-in-time compilation, ahead-of-time compilation, and profile-guided optimization; it is misleading to describe all current Android execution as “interpreted” or “compiled once into native code.” The runtime’s [JIT compiler documentation](https://source.android.com/docs/core/runtime/jit-compiler) explains how JIT and profile-guided compilation interact. For broader context, see [[android-art-runtime]] and [[jvm-basics-history]].

Zygote is a process-launch mechanism: the system starts Zygote for an ABI, loads commonly used runtime and framework state, then forks app and other processes from it. Forking can share unchanged memory pages using copy-on-write. Once one process changes a shared page, that process receives a private copy of that page. This can reduce duplicated startup work and memory, but it does not make app startup instantaneous, guarantee a fixed amount of shared RAM, or mean that two processes can freely mutate the same objects. Android’s [Zygote documentation](https://source.android.com/docs/core/runtime/zygote) describes this role.

### Native libraries and hardware abstraction layers

Native libraries provide lower-level runtime, graphics, media, cryptography, database, and other capabilities. Some app APIs eventually use native code; that does not mean every app must call native libraries directly. JNI and native code introduce ABI, memory-safety, build, and debugging concerns of their own.

A Hardware Abstraction Layer (HAL) defines interfaces between Android platform services and device-specific implementations. A camera service can coordinate a stable Android-facing contract while a vendor implementation handles the hardware-specific details. HAL is an interface boundary, not necessarily one library or one process. Depending on the subsystem and device, implementation and transport details differ.

For new HALs, Android’s guidance uses AIDL starting with Android 11; existing interfaces may use HIDL and are migrated selectively. Do not infer that every device has migrated every HAL, or that all HALs use one transport. See the [HAL overview](https://source.android.com/docs/core/architecture/hal) and [AIDL for HALs](https://source.android.com/docs/core/architecture/aidl/aidl-hals).

### Linux kernel and device interfaces

Android uses the Linux kernel with Android-specific integration and a Generic Kernel Image (GKI) approach intended to separate a common kernel from vendor-specific modules. The kernel owns process scheduling, virtual memory, filesystems, networking, many device interfaces, and security mechanisms such as SELinux enforcement. A hardware driver is one way that kernel code communicates with a device; many Android APIs never directly exercise a hardware driver on the app’s behalf.

A system call enters the kernel, but an app API is not automatically a system call. A framework function can perform local computation, make a Binder call, issue file or socket operations, or do several of these. A context switch is a scheduler event, not a synonym for every kernel entry or IPC. Keeping those terms distinct makes performance analysis less mysterious. See the [Android kernel overview](https://source.android.com/docs/core/architecture/kernel).

## Binder: a boundary with identity, scheduling, and failure modes

Binder is Android’s kernel-mediated IPC mechanism. A client sends a transaction to a Binder node, including a method code and arguments; the kernel driver routes the transaction to the receiving process and an available Binder thread. Generated AIDL code can define typed interfaces, while the Binder runtime handles transaction mechanics and caller identity. The [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview) describes this path.

IPC is more expensive and failure-prone than an ordinary in-process method call. Data must be encoded or otherwise represented for transfer, the kernel coordinates delivery, and the receiver must run. The exact copies and data path depend on the interface and payload; avoid universal “one-copy” or fixed-throughput claims. Large image or media payloads commonly need buffer-oriented designs rather than repeatedly parceling the payload itself.

A synchronous Binder call can block the calling thread while the remote service works. If the caller is the main/UI thread, waiting too long can make the interface unresponsive and contribute to an Application Not Responding (ANR). AIDL methods may also be one-way asynchronous, but “one-way” changes reply and ordering semantics; it does not make the receiver infinitely fast or remove resource and error considerations. Binder services use Binder threads, and a service must account for concurrency, reentrancy, caller identity, permission checks, and service/process death.

A normal HTTPS request from an app to its own backend is not Binder IPC. It travels through the networking APIs and kernel socket/network path. A camera API or package-manager lookup may use Binder because it asks a local Android service to act on behalf of the app. This distinction is useful when choosing a tracing tool: inspect Binder transactions for service communication, and inspect sockets/DNS/TLS for network traffic.

To study Binder as an explicit contract rather than only as a diagram, continue to [[android-binder-ipc]].

## Isolation: process, UID, permissions, and SELinux

Android assigns applications Linux identities and uses process-level isolation so one app’s code does not automatically gain access to another app’s private memory and files. App-private data is protected by the app’s identity and filesystem permissions. Android’s [app sandbox documentation](https://source.android.com/docs/security/app-sandbox) explains the model. Legacy shared-UID arrangements exist, so “every installed package always has one unique UID” is too absolute; modern design should not depend on sharing a UID between unrelated apps.

Permission checks exist at more than one level. The framework and a system service may verify that the caller declared or was granted a permission before serving a request. Linux discretionary controls and SELinux mandatory access control further restrict what processes can do. SELinux can deny operations even to a process with broad Unix privileges; it is not a substitute for application-level authorization. See [Android SELinux](https://source.android.com/docs/security/features/selinux).

Exported components and IPC interfaces create explicit trust boundaries. A component that another app can start must validate untrusted input and caller authority. An Intent filter selects a route; it is not an authorization check. Content providers should enforce access rules, and temporary content-URI grants are preferable to exposing raw file paths. These app-facing principles and examples are covered in [[android-app-components]].

## Processes, lifecycle, and memory pressure

A component lifecycle does not guarantee that its process remains alive. Android may kill a cached or otherwise reclaimable process under memory pressure; it does not promise to call every cleanup callback first. Process importance is dynamic and affected by current user-visible work, bindings, foreground execution, and platform policy. There is no universal fixed priority ladder that guarantees a particular app will survive.

The low memory killer daemon (`lmkd`) observes memory pressure and applies policy to reclaim memory by killing processes considered less essential. Its behavior depends on the system’s state and configuration; it is not a fixed timer and cannot guarantee that an app will be kept alive. The [lmkd documentation](https://source.android.com/docs/core/perf/lmkd) describes its role. Therefore, persist durable user work before the process is at risk, restore UI state from saved or durable sources, and treat process death as a normal recovery case. Do not use an in-memory singleton as the only copy of a user’s unsent order.

ART garbage collection reclaims unreachable managed objects, but collection algorithms and pauses vary across releases, devices, heap conditions, and workloads. There is no universal “2 ms” pause guarantee. Garbage collection cannot release objects that the app still references, nor does it automatically solve native memory leaks. Diagnose allocation and pause behavior with measurements on the relevant workload; see [[garbage-collection-explained]] and [[android-process-memory]].

## Trace a failure from the boundary inward

Suppose tapping **Scan label** produces a black preview. Start at the app contract and narrow the failure boundary instead of assuming “the HAL is broken.”

1. **App/UI:** Is the user action delivered? Does the Activity remain in the expected lifecycle state? Is the camera permission granted? Is the app’s callback or coroutine still collecting results?
2. **Framework/service:** Does the camera API report a permission, availability, or configuration error? Is the app blocking its main thread while waiting? Inspect system logs and the relevant service state.
3. **Binder:** Is there a remote call that is blocked, failing, or targeting a dead service? Check whether the interface is synchronous and whether caller identity and permissions are correct.
4. **HAL/vendor implementation:** Does the device provide the required camera capability and supported stream configuration? Device implementations can differ even when the app-facing API is stable.
5. **Kernel/device:** Is the device node, driver, or hardware reporting an error? This is lower-level investigation and often requires device-specific or privileged diagnostic access.

Useful observation tools answer different questions. On a test device you own, `adb shell dumpsys meminfo <package_name>` reports memory information for a package; the `-d` option adds Dalvik/ART details. Logs, traces, profiler output, and subsystem-specific dumps can add evidence. `dumpsys` output is diagnostic, not a stable app API; fields vary across Android versions and device builds. The official [dumpsys guide](https://developer.android.com/tools/dumpsys) describes the command. These commands were not run against a user device as part of this chapter review.

Use the same boundary-first method for an HTTPS request: first inspect the app’s request construction and callback, then DNS/TLS/socket errors, and only then the remote service. Do not debug a backend response by starting with the camera HAL simply because both systems live on Android.

## Misconceptions worth replacing

| Shortcut claim | Better model |
|---|---|
| “Every component is a process.” | Components are app entry points and contracts; multiple components commonly share one process. |
| “Every API call passes through `system_server`.” | Some framework APIs are local; others call a service. Follow the specific API and operation. |
| “Binder is a fast local function call.” | Binder is IPC with scheduling, marshaling, identity, blocking, and failure behavior. |
| “Zygote gives every app a fixed shared-memory bonus.” | Forking can share unchanged pages through copy-on-write; actual memory use depends on pages, runtime, and workload. |
| “Android always compiles apps once, or always interprets them.” | ART behavior combines runtime techniques and profile-guided work; details vary by version and device. |
| “The service/process priority table guarantees survival.” | Importance changes with system state; processes can be killed, sometimes without a final callback. |
| “Every hardware-related app call goes through a HAL.” | HALs serve hardware-facing subsystem boundaries; ordinary app networking is a counterexample. |

These corrections matter because architecture is a set of contracts and mechanisms, not a list of slogans. When a claim includes a number, a guaranteed order, “always,” or “every,” ask which Android release, device, API contract, and measured workload make it true.

## A compact model to carry forward

When investigating Android behavior, ask four questions:

1. **Who owns the policy?** The app, a framework library, a system service, a HAL implementation, or the kernel?
2. **Which boundary is crossed?** An in-process method, Binder transaction, system call, socket, file operation, or device interface?
3. **What identity and lifetime apply?** Which process and UID execute the work, which permission is checked, and can the process or service disappear?
4. **What observation can prove it?** API result, trace, log, service dump, memory profile, kernel diagnostic, or a reproducible test?

This model connects naturally to [[android-boot-process]] for startup, [[android-activity-lifecycle]] for UI state, [[android-binder-ipc]] for IPC mechanics, and [[os-processes-threads]] for the general OS model. For a runnable app-level example of explicit Intent routing and manifest exposure, see the `app-components-lab` beside [[android-app-components]].

## References

- [Android platform architecture](https://source.android.com/docs/core/architecture)
- [Android bootloader](https://source.android.com/docs/core/architecture/bootloader)
- [Android kernel](https://source.android.com/docs/core/architecture/kernel)
- [Hardware abstraction layer](https://source.android.com/docs/core/architecture/hal)
- [AIDL for HALs](https://source.android.com/docs/core/architecture/aidl/aidl-hals)
- [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview)
- [Zygote](https://source.android.com/docs/core/runtime/zygote)
- [Android Runtime](https://source.android.com/docs/core/runtime)
- [JIT compiler](https://source.android.com/docs/core/runtime/jit-compiler)
- [Low memory killer daemon](https://source.android.com/docs/core/perf/lmkd)
- [App sandbox](https://source.android.com/docs/security/app-sandbox)
- [SELinux in Android](https://source.android.com/docs/security/features/selinux)
- [Process lifecycle](https://developer.android.com/guide/components/activities/process-lifecycle)
- [dumpsys](https://developer.android.com/tools/dumpsys)
