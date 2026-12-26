---
title: "Android and the Linux kernel: drivers, isolation, memory, and power"
aliases:
  - "Android kernel integration"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
lang: en
status: reviewed
cs-foundations:
  - operating-system-kernel
  - process-isolation
  - shared-memory
  - resource-control
  - power-management
related:
  - "[[android-architecture]]"
  - "[[android-boot-process]]"
  - "[[android-binder-ipc]]"
  - "[[android-process-memory]]"
  - "[[os-memory-management]]"
  - "[[os-processes-threads]]"
prerequisites:
  - "[[android-architecture]]"
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
primary_sources:
  - title: "Android kernel overview"
    url: "https://source.android.com/docs/core/architecture/kernel"
    accessed: 2026-11-06
  - title: "Generic Kernel Image"
    url: "https://source.android.com/docs/core/architecture/kernel/generic-kernel-image"
    accessed: 2026-11-06
  - title: "Android SELinux"
    url: "https://source.android.com/docs/security/features/selinux"
    accessed: 2026-11-06
tags:
  - topic/android
  - topic/linux-kernel
  - topic/internals
  - type/deep-dive
  - level/advanced
reading_time: 19
difficulty: 8
---

# Android and the Linux kernel: drivers, isolation, memory, and power

Android is built on the Linux kernel, but a phone is not simply a desktop Linux distribution with a mobile interface. The platform combines upstream Linux facilities with Android Common Kernel changes, vendor modules, framework services, security policy, resource control, and hardware-specific implementations. The exact combination varies by launch version, device, kernel branch, and build configuration.

This chapter groups the most useful kernel-adjacent mechanisms by the problem they solve: stable kernel updates (GKI/KMI), process communication (Binder), sharing camera/GPU buffers (DMA-BUF), memory pressure (lmkd/PSI), sleep and power, isolation (SELinux/seccomp), shared storage (FUSE), and resource scheduling (cgroups/task profiles/EAS). The goal is not to memorize a historical list of “Android patches.” It is to identify which boundary owns an observed behavior and what evidence would confirm it.

**Prerequisites:** basic processes, virtual memory, system calls, and IPC; start with [[android-architecture]], [[os-processes-threads]], and [[os-memory-management]].

## A map of responsibilities

A camera preview offers a concrete example. The application asks a framework API to configure a camera; a service checks policy and coordinates the device. A camera provider and hardware implementation exchange frame buffers with the camera driver and often a GPU or display path. Binder carries control requests between processes; DMA-BUF can carry a shareable buffer handle between components. Those two kernel facilities solve different problems.

```mermaid
flowchart LR
  App[App: request preview] --> API[Framework camera API]
  API -->|Binder control request| Service[Camera system service]
  Service --> Provider[Provider and vendor HAL]
  Provider --> Driver[Kernel camera driver]
  Driver --> Sensor[Camera sensor]
  Provider -. shared buffer handle on supported path .-> Buffer[DMA-BUF buffer]
  Buffer --> GPU[GPU or display consumer]
  Security[SELinux and seccomp policy] -. constrain .-> Service
  Pressure[Memory pressure signals] --> Lmkd[lmkd evaluates reclaim policy]
  Lmkd -->|may terminate a reclaimable process| App
```

This is a teaching model, not a trace guaranteed for every camera stack. Devices differ in process boundaries, buffer paths, hardware, permissions, and vendor implementation. A normal request to an app’s HTTPS backend is a counterexample: it uses networking and sockets; a device HAL is not a universal stage in every Android request. See [[android-architecture]] for the wider platform map and [[android-binder-ipc]] for Binder’s contract.

## Android’s kernel is a platform contract, not one binary

The Linux kernel owns low-level mechanisms such as scheduling, virtual memory, system calls, filesystems, networking, and driver interfaces. Android’s platform code and vendor code interact with it through kernel APIs and device interfaces. A driver may be built into the kernel or loaded as a module; which choice is appropriate depends on boot, hardware, security, and update constraints.

Android Common Kernel (ACK) branches carry Android-specific changes alongside upstream Linux work. Project Treble separated vendor/device implementation boundaries from the framework interface, but it did not eliminate device-specific kernel work. A handset may include modules, configuration, and drivers that another device does not have.

### GKI and KMI

Generic Kernel Image (GKI) separates a common kernel image from vendor-specific modules. Its Kernel Module Interface (KMI) defines a deliberately constrained interface for supported vendor modules so the generic kernel and modules can be updated with clearer compatibility rules.

“KMI” does **not** mean that Android promises an indefinitely stable ABI for every Linux kernel symbol. Compatibility is scoped to the supported GKI kernel release and its ABI policy; vendors must build and validate against the relevant KMI. Nor does “GKI” mean there is one identical kernel binary for every Android phone. Device launch version, kernel version, architecture, configuration, modules, and support policy still matter.

This distinction is useful during an OTA investigation. A module built for the wrong KMI may fail to load or bind even when the kernel image itself boots. A successful kernel build alone does not establish that device firmware, vendor modules, HALs, or the framework work together. Start with the [Android kernel overview](https://source.android.com/docs/core/architecture/kernel) and [GKI project documentation](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image); use the specific release’s ABI monitoring and module guidance before changing a production build.

## Binder transports control; it is not a shared-memory shortcut

Binder is Android’s kernel-mediated IPC mechanism. A process calls a local proxy; a transaction identifies the destination node and method and carries marshaled arguments. The Binder driver routes the transaction to the receiving process and a Binder thread. Caller identity and transaction semantics allow a service to make authorization decisions.

Binder is not an ordinary in-process call: the caller and receiver have separate address spaces, work can block or fail, and the receiving process must run. The kernel copies transaction data to the target process; calling this universally “one-copy” hides the real memory and scheduling costs. Large image or video payloads should generally use an appropriate buffer-sharing interface rather than repeatedly placing the payload in ordinary Binder arguments.

Binder transaction memory is a practical boundary. Many outstanding transactions share a process’s transaction buffer. A failure such as `TransactionTooLargeException` may reflect the total in-flight transaction state, not simply one argument exceeding a universal payload number. Keep control messages small, pass stable identifiers or buffer handles where appropriate, and understand lifetime, ownership, and access checks for any shared resource.

A synchronous call can block the caller. If UI work waits on a remote service, the visible consequence may be a frozen frame or an ANR. Moving a call to a worker thread avoids blocking the UI but does not make the remote work free, bounded, or reliable. One-way calls change the response contract; they do not guarantee that the receiver has capacity or has completed the operation. See the [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview), the [`TransactionTooLargeException` reference](https://developer.android.com/reference/android/os/TransactionTooLargeException), and [[android-binder-ipc]].

### Follow the control path separately from the data path

Imagine an app asks a camera service for a frame. Binder can carry the request, permission-relevant caller identity, and a small buffer handle. The frame itself may be shared through a graphics or DMA-BUF contract. That does not mean Binder “hands off” the data automatically: the producer and consumer still need compatible formats, ownership rules, fences or other synchronization, and a lifetime policy. If the frame is copied into a byte array and then sent as an ordinary transaction, the program has chosen a different data path with extra allocation and copy costs.

```mermaid
flowchart LR
  subgraph Control[Binder control path]
    direction LR
    App[App process] -->|small request| Binder[Binder transaction]
    Binder --> Service[Receiving service]
  end
  subgraph Data[Shared-buffer data path]
    direction LR
    Producer[Camera / codec / GPU producer] -->|DMA-BUF handle| Buffer[Shared allocation]
    Buffer --> Consumer[GPU / codec / display consumer]
  end
  Producer -. format, ownership, synchronization .-> Consumer
  Service -. caller authorization .-> Policy[Framework and SELinux policy]
```

The dashed arrows are not a claim that SELinux or storage participates in every camera call. They remind the reader that access policy is a parallel concern, while Binder and the buffer path carry different kinds of work. See [[android-binder-ipc]] and [[android-architecture]].

## Sharing large buffers: DMA-BUF, not a magic physical address

Camera, codec, GPU, and display pipelines may need multiple processes or devices to work with the same large frame without serializing it as a normal message. DMA-BUF provides a shareable file-descriptor-based buffer interface. A producer exports a buffer; a consumer imports or maps it using the relevant driver/API. The handle is a capability to refer to a buffer under the system’s access policy; it is not proof that every allocation is physically contiguous or that every device can access it identically.

CPU and device access may need explicit synchronization and cache-coherency handling. The correct API and synchronization contract depends on the subsystem and driver. Application code should use Android’s camera, media, graphics, and hardware APIs rather than directly opening kernel heaps or guessing `/dev` nodes. The [Android DMA-BUF heaps documentation](https://source.android.com/docs/core/architecture/kernel/dma-buf-heaps) explains Android’s heap model; the Linux [DMA-BUF documentation](https://docs.kernel.org/driver-api/dma-buf.html) describes the kernel sharing framework.

ION was an earlier Android allocator interface. Android documentation describes migration toward DMA-BUF heaps for supported kernel/device combinations. This is an evolution, not a claim that every old driver or product has removed ION. When debugging a camera/GPU memory issue, ask which buffer allocator the build uses, who owns each file descriptor, how long the buffer remains referenced, and whether CPU/device synchronization matches the API contract.

### A note on ashmem and `memfd_create`

Older Android systems used ashmem, an Android-specific shared-memory interface. Linux later gained `memfd_create`, which creates an anonymous file that processes can map and, depending on flags and seals, constrain. These are related shared-memory tools, not interchangeable ABIs: supported kernels, userspace consumers, and compatibility layers vary. Android application developers should prefer public framework APIs for inter-process data rather than calling an old kernel interface directly. See the Linux [`memfd_create(2)` reference](https://man7.org/linux/man-pages/man2/memfd_create.2.html) for its actual contract.

## Memory pressure: `lmkd` and PSI

Android needs to reclaim memory without making the interactive system unusable. The low memory killer daemon (`lmkd`) observes memory pressure and can terminate processes the system considers more reclaimable. Its inputs and strategy depend on kernel capabilities and Android/device configuration. It is not a fixed “free RAM below X, kill app Y” rule, and it does not promise an application a final callback before process death.

Pressure Stall Information (PSI), when enabled and used by the system, measures time tasks spend stalled for resources such as memory. `lmkd` can use PSI; other pressure signals or compatibility mechanisms may be relevant on different kernels. The daemon considers system state and process importance rather than a universal memory-size threshold. See the [Android lmkd documentation](https://source.android.com/docs/core/perf/lmkd).

For app developers, the implication is architectural: persist user work before it is at risk, make transient UI state reconstructible, and treat process death as recoverable. A visible foreground service affects process importance and policy but is not a permanent memory reservation. `lmkd` is also not interchangeable with the kernel’s generic OOM handling; both kernel memory management and Android policy affect what the user observes. Continue to [[android-process-memory]] and [[garbage-collection-explained]].

## Power: wake locks and wakeup sources

A phone spends much of its time in low-power states. The platform and kernel coordinate suspend, device wake events, alarms, and active work. A **kernel wakeup source** tracks a device or event that must prevent or abort suspend. An app-facing `PowerManager.WakeLock` is a framework API that requests a specific power behavior; it is not the same object or abstraction as a kernel `wakeup_source`.

A partial wake lock can keep the CPU running while the display is off, but holding it longer than necessary drains battery. Use bounded work APIs and release locks in every completion and cancellation path. For scheduled deferrable work, WorkManager or the appropriate platform scheduler is usually a better fit than an indefinite wake lock. A wake lock does not make work durable, guarantee network access, or exempt the app from background policy. Read the Android [wake-lock guide](https://developer.android.com/develop/background-work/background-tasks/awake/wakelock) and [[android-app-components]].

This is also a useful counterexample to the claim “all Android power management is in the kernel.” Apps request behavior through framework APIs; system services and kernel interfaces coordinate the request; hardware firmware and drivers implement device-specific power transitions.

## Security: several mechanisms, different jobs

### SELinux controls access by type and domain

Android uses SELinux mandatory access control (MAC) to confine processes and mediate access to resources. A process runs in a security domain; files and services have labels; policy rules determine which interactions are allowed. SELinux can deny an operation even when ordinary Unix permissions or process credentials would otherwise allow it.

This does not mean an SELinux label is an app permission, nor that setting a permissive rule is a safe fix. An `avc: denied` message is evidence that policy blocked a specific operation. Determine the intended caller, resource label, and security boundary before changing policy. Broad allow rules can turn an isolated defect into a larger attack surface. The [Android SELinux guide](https://source.android.com/docs/security/features/selinux) describes enforcement and policy development.

### seccomp filters system-call entry points

seccomp-BPF can restrict which system calls a process may invoke. Android’s app sandbox combines kernel UID/process isolation, SELinux policy, framework permission checks, and syscall filtering; no single mechanism replaces the others. A syscall filter does not validate the meaning of every argument, authorize a business action, or protect against all bugs in an allowed syscall. Filters are tailored to process roles and platform versions, not one universal fixed count of allowed calls. The [app sandbox documentation](https://source.android.com/docs/security/app-sandbox) describes the layers.

### AVB and `dm-verity` protect different times in the path

Android Verified Boot checks boot integrity and version policy as the device starts. `dm-verity` verifies blocks from protected partitions as they are read. These mechanisms help establish a trusted system image and detect changed data, but they do not encrypt all user data or guarantee that an app’s own authorization logic is correct. See [[android-boot-process]] and the [Verified Boot documentation](https://source.android.com/docs/security/features/verifiedboot).

## Shared storage: FUSE is a mediation path, not a universal filesystem

For shared or emulated external storage, Android may use a userspace filesystem path to mediate operations, apply storage policy, and support compatibility. FUSE involvement depends on the Android release, storage type, API, and device implementation. It is wrong to say every file access on Android passes through FUSE, or that every `/sdcard` performance issue has the same cause.

Apps should use `MediaStore`, the Storage Access Framework, or their app-private storage according to the data and sharing contract. Those APIs express ownership, consent, and access more clearly than direct path assumptions. When bulk media operations are slow, identify whether the workload is metadata-heavy, many small file operations, or large streaming I/O; then profile the actual path. Consult [Android storage documentation](https://source.android.com/docs/core/storage/scoped) and the platform’s current storage behavior rather than assuming the historic `sdcardfs` implementation remains universal.

## CPU and memory resource control: cgroups, task profiles, and EAS

Control groups (cgroups) let the system group processes or threads and apply resource controllers. Android task profiles provide a higher-level configuration interface that can place work into appropriate cgroups. This lets the platform express policy such as foreground, background, restricted, or service work without exposing one fixed filesystem layout as a public app API.

Cgroup version, controller availability, paths, and profile definitions vary by launch version and device. A cgroup is a resource-control mechanism, not a security permission and not a promise of a fixed CPU share. Developers should not write to Android’s cgroup filesystem from an app.

Energy-Aware Scheduling (EAS) uses an energy model to help the scheduler choose placement on supported heterogeneous CPUs. It is not a guarantee that every Android device uses the same big.LITTLE topology, scheduler configuration, or energy model. Thermal controls, CPU frequency governors, device policy, and workload all affect observed performance. The [Android cgroups guide](https://source.android.com/docs/core/perf/cgroups) describes task profiles and controller configuration; Linux’s [EAS documentation](https://docs.kernel.org/scheduler/sched-energy.html) describes the scheduler model.

A high-priority real-time scheduling policy is not a general optimization tool. Misusing it can starve ordinary work and cause worse latency or instability. First measure scheduling delay and identify the responsible thread; then use the platform-supported mechanism for that component.

## Investigate a symptom without guessing the layer

Suppose a camera-heavy app disappears when the user returns to it. A disciplined investigation separates several hypotheses:

1. **Was the app process reclaimed?** Check process/lifecycle evidence and durable-state restoration. Do not infer “kernel crash” from a recreated Activity.
2. **Was memory pressure present?** On a device/build where access permits, inspect available memory-pressure telemetry and `lmkd` logs. Compare app memory behavior with the workload and device class.
3. **Was a buffer leaked or retained?** Inspect buffer ownership across camera, codec, GPU, and display consumers. A file descriptor that remains referenced can keep storage alive; do not assume Java GC releases every native/device reference immediately.
4. **Did security policy deny an operation?** Inspect the relevant denial and labels. Do not disable SELinux to make the error disappear.
5. **Did power policy defer work?** Check whether the task needed immediate execution and whether the chosen API permits it. A wake lock cannot replace a durable-work contract.

On a test device you own, these read-only commands can provide a first observation when available:

```sh
adb shell dumpsys meminfo <package_name>
adb shell cat /proc/pressure/memory
adb logcat -b all -d | grep -iE 'lmkd|avc: denied|lowmemorykiller'
```

The pressure file and detailed logs may be unavailable or restricted on a retail build. Their absence does not prove there was no pressure or policy event. No device command was run for this chapter review.

## Misconceptions worth replacing

| Shortcut claim | Better model |
|---|---|
| “Android is a different kernel from Linux.” | Android uses Linux plus Android Common Kernel work, configuration, vendor modules, and platform-specific userspace. |
| “GKI is one binary that runs on every device.” | GKI provides a generic kernel/KMI model within supported kernel and device launch constraints; vendor modules and configuration still differ. |
| “Binder is a one-copy shared-memory call.” | Binder is IPC with transaction copying, scheduling, identity, and a process-shared transaction buffer. Large data needs a buffer-oriented contract. |
| “ION is gone from every Android device.” | DMA-BUF heaps are the newer supported direction; older products and vendor paths may still have legacy interfaces. |
| “lmkd kills at a fixed free-RAM threshold.” | Policy depends on pressure signals, process importance, kernel support, and system configuration. |
| “A foreground service cannot be killed.” | It can affect importance and policy, but does not make process lifetime permanent. |
| “Wake locks are how to keep any background job alive.” | They control power behavior temporarily; schedulers and durable work APIs define when work can run and how it survives. |
| “SELinux denial means Android permissions are broken.” | SELinux is a separate kernel-enforced policy layer; inspect the denied operation and labels. |
| “FUSE mediates every Android file path.” | FUSE can mediate particular shared-storage paths; app-private files, other filesystems, and device versions differ. |
| “EAS guarantees the fastest or most energy-efficient CPU.” | It is a scheduler model using device energy data; actual placement depends on supported topology, configuration, thermal state, and workload. |

## Check your model

1. A screen freezes while a service call is running. Which process is the caller, which thread is waiting, and is the call synchronous? Why does changing threads improve responsiveness without guaranteeing completion?
2. A preview is corrupted only under load. What evidence would distinguish a format mismatch, stale buffer ownership, missing synchronization, and process reclamation?
3. An OTA boots the new kernel but a vendor module fails to load. Which kernel release and KMI was the module built for, and what device-specific configuration must also match?
4. An app receives an SELinux denial while reading a shared file. Why is broadening an allow rule or disabling SELinux an unsafe first response? Which public storage API expresses the intended access more directly?
5. A process is killed despite a foreground service and a wake lock. What do those mechanisms influence, and what guarantees do they not provide?

A strong answer names an observable boundary and a testable hypothesis. “Android memory is complicated” is not yet a debugging plan; “the process was reclaimed during elevated PSI, and state restoration omitted the active capture identifier” is a claim that can be checked against logs, lifecycle behavior, and app state.

## Further reading

- [[android-architecture]] — where the kernel fits relative to framework, services, Binder, and HALs.
- [[android-boot-process]] — how the verified kernel and early userspace start.
- [[android-binder-ipc]] — Binder interfaces, identity, threading, and transaction behavior.
- [[android-process-memory]] — app memory, process importance, and reclaim.
- [[os-memory-management]] — general mechanisms beneath Android’s platform policy.

## Primary references

- [Android kernel overview](https://source.android.com/docs/core/architecture/kernel)
- [Generic Kernel Image](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image)
- [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview)
- [TransactionTooLargeException](https://developer.android.com/reference/android/os/TransactionTooLargeException)
- [DMA-BUF heaps](https://source.android.com/docs/core/architecture/kernel/dma-buf-heaps)
- [Linux DMA-BUF](https://docs.kernel.org/driver-api/dma-buf.html)
- [`memfd_create(2)`](https://man7.org/linux/man-pages/man2/memfd_create.2.html)
- [Low memory killer daemon](https://source.android.com/docs/core/perf/lmkd)
- [Android wake lock guide](https://developer.android.com/develop/background-work/background-tasks/awake/wakelock)
- [Android SELinux](https://source.android.com/docs/security/features/selinux)
- [App sandbox](https://source.android.com/docs/security/app-sandbox)
- [Android storage](https://source.android.com/docs/core/storage/scoped)
- [Android cgroups and task profiles](https://source.android.com/docs/core/perf/cgroups)
- [Linux EAS](https://docs.kernel.org/scheduler/sched-energy.html)
- [Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot)
