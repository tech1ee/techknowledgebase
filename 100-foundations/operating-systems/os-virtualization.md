---
title: "Virtualization and containers: kernels, authority and resources"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - virtualization
  - containers
  - topic/docker
  - kvm
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
  - "[[os-scheduling]]"
  - "[[docker-for-developers]]"
  - "[[kubernetes-basics]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
  - "[[os-scheduling]]"
reading_time: 30
difficulty: 6
---

# Virtualization and containers: kernels, authority and resources

A process reports PID 1 and UID 0 inside a container, yet the host sees a different PID and may see a different UID. A VM reports four CPUs even when its vCPU threads are waiting for host execution time. These observations describe different views and scheduling layers; none alone establishes exclusive resources or a complete security boundary.

Virtualization lets software run against a mediated machine interface. Containers organize processes through a selected combination of kernel mechanisms, packaging and runtime policy. Start with [[os-processes-threads]], [[os-memory-management]] and [[os-scheduling]]. This chapter connects those foundations to VM execution, Linux namespaces, resource hierarchies and deployment choices, with explicit examples of what configuration can and cannot prove.

## Identify which kernel receives the application's system calls

In an ordinary Linux container, application system calls reach the shared Linux kernel. Namespaces can give processes different views of resources, and other mechanisms restrict authority and consumption. A conventional VM instead runs a guest kernel against virtualized CPU, memory and device interfaces. Its applications call the guest kernel; the VMM and host mediate the guest's machine access.

```mermaid
flowchart LR
    A["Container applications"] --> B["Shared host kernel: namespaces and policy"]
    C["Guest applications"] --> D["Guest kernel"]
    D --> E["Virtual CPU, memory and devices"]
    E --> F["VMM, host kernel and hardware support"]
    B --> G["Host hardware and resource limits"]
    F --> G
```

The distinction is useful for compatibility as well as isolation. A Linux userspace image does not supply its own independent Linux kernel in an ordinary container. A VM supplies a guest kernel, but the available CPU architecture, firmware, drivers and hypervisor features still constrain what can run. Hardware-assisted virtualization and instruction-set emulation are different mechanisms. [QEMU's introduction](https://www.qemu.org/docs/master/system/introduction.html) distinguishes its accelerators from TCG's CPU emulation.

The labels “type 1” and “type 2” describe broad arrangements rather than a reliable performance ranking. KVM's kernel interfaces, a userspace VMM's device model, the host scheduler and hardware virtualization support divide responsibilities. Calling KVM both a disguised hosted hypervisor and a guaranteed bare-metal-speed system adds little explanatory value. Its [API documentation](https://docs.kernel.org/virt/kvm/api.html) shows the concrete VM, vCPU, memory-region and execution interfaces.

A VM exit transfers control for a condition requiring hypervisor handling; it is not a synonym for every guest instruction or system call. Many guest instructions execute using hardware support without userspace device emulation. Guest and host scheduling can still delay progress, and a blocked device request can cross several queues. The relevant cost depends on the path being exercised.

Gerald J. Popek and Robert P. Goldberg's *Formal requirements for virtualizable third generation architectures* is a 1974 conceptual root. The [bibliographic record](https://api.crossref.org/works/10.1145/361011.361073) verifies authorship and publication here; the original paper's complete proof was not retrieved. Do not turn a historical sufficient-condition slogan into an audit of every modern architecture, binary translator or security property.

## Guest addresses require another translation boundary

A guest process uses guest virtual addresses. Its guest page tables map those to guest physical addresses; a second-stage mechanism maps the guest's physical view onto host backing. Implementations may use hardware-assisted two-dimensional paging, shadow mappings or other supported arrangements. KVM's [x86 MMU documentation](https://docs.kernel.org/virt/kvm/x86/mmu.html) describes its address domains and translation responsibilities.

```python
from virtualization_models import Page, TranslationFault, nested_translate

guest = {1: Page(frame=7, readable=True, writable=True)}
second_stage = {7: Page(frame=90, readable=True, writable=False)}
assert nested_translate(guest, second_stage, 4096 + 37) == 90 * 4096 + 37
try:
    nested_translate(guest, second_stage, 4096 + 37, access="write")
except TranslationFault as error:
    assert error.stage == "second stage" and error.reason == "permission"
else:
    raise AssertionError("guest permission bypassed second-stage protection")
```

The declared model uses equal-sized 4 KiB pages and preserves the page offset. Both stages must allow the requested operation. It does not emulate hardware TLBs, mixed large pages, guest page-table walks or actual isolation. A guest-visible address is therefore not permission to access an arbitrary host address, but the example is arithmetic about a boundary rather than a demonstration that a deployed VMM enforces it.

Nested translation does not mean every access performs two fresh full page walks: translation caches and hardware support change the path. Nor does guest physical memory size equal immediately resident host RAM. The VMM's mappings, host demand allocation, memory accounting, optional ballooning and pressure all matter. A memory-saving feature such as deduplication has its own sharing and security tradeoffs; it is not free capacity that every deployment can assume.

Device mediation adds another boundary. Emulating a legacy device provides compatibility; a virtio driver uses a defined virtual-device interface and queues. Backend placement can change the number of exits, copies and host contexts. The [Linux virtio introduction](https://docs.kernel.org/driver-api/virtio/virtio.html) explains the driver/device relationship. Neither virtio nor device passthrough removes the need for buffer ownership, DMA mapping and isolation analysis from [[os-io-devices]].

## Namespaces change views; permissions still govern actions

Linux namespaces cover mount, PID, network, user, IPC, UTS, cgroup and selected time-related state. A runtime may create a namespace, join an existing one or inherit a view. They are not eight automatic new universes for every container. [The namespace overview](https://man7.org/linux/man-pages/man7/namespaces.7.html) and the [OCI Linux configuration](https://raw.githubusercontent.com/opencontainers/runtime-spec/main/config-linux.md) describe those choices.

A PID namespace gives processes namespace-relative numbers. Its init process has special signal and child-reaping responsibilities; if that namespace init exits, the kernel terminates the remaining processes in the namespace. This is why launch and signal-forwarding behavior matter for container PID 1. Host-visible PIDs and namespace relationships remain relevant to supervision; consult [PID namespaces](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html).

A mount namespace controls the mount view, not a separate physical disk or an automatic copy of every file. A bind mount can deliberately expose host-backed data. A network namespace scopes interfaces, routes and related network state; connectivity can be provided through a bridge, another backend, shared networking or explicit host networking. A private network view does not by itself enforce an egress policy or authenticate peers.

A user namespace maps identities between views. Mapping container UID 0 to host UID 100000 is possible, but it is configuration, not the definition of “container.” The simplified range arithmetic is:

```python
from virtualization_models import UIDMapping, cpu_ceiling
from fractions import Fraction

mapping = UIDMapping([(0, 100000, 65536)])
assert mapping.outside(0) == 100000
assert mapping.outside(1000) == 101000
assert mapping.outside(65536) is None
assert UIDMapping([(0, 0, 1)]).outside(0) == 0  # Identity mapping is a different policy.
assert cpu_ceiling(8, [(200000, 100000), (50000, 100000)]) == Fraction(1, 2)
```

An unmapped ID is not silently host root. The model returns `None` to make the gap visible; it is not the kernel's complete overflow-ID or authorization behavior. Real mapping creation has parent-namespace, capability and range constraints described in [user namespaces](https://man7.org/linux/man-pages/man7/user_namespaces.7.html).

Changing a Dockerfile's `USER`, remapping container UIDs, and running a rootless engine solve different parts of the authority problem. With Docker user-namespace remapping, the daemon can still run with host privilege. Rootless mode also runs the daemon in an unprivileged user context, with documented prerequisites and limitations. Compare [userns-remap](https://docs.docker.com/engine/security/userns-remap/) and [rootless mode](https://docs.docker.com/engine/security/rootless/); inspect the actual deployment before asserting that container root equals or differs from host root.

## Resource limits form a hierarchy, not a private machine reservation

Cgroups account for and control selected resource populations. Namespaces affect views; a cgroup namespace does not itself assign a CPU or memory budget. With cgroup v2, a child is constrained by the effective hierarchy as well as its own settings. The [kernel cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html) defines the individual controllers and interfaces.

`cpu.max` expresses quota and period for its applicable scheduling workload, while `cpu.weight` expresses relative allocation under contention. A quota of 50000 microseconds per 100000-microsecond period describes half a logical CPU's aggregate time budget in that accounting model. It does not dedicate a half-core, guarantee half-core service, or require execution to be uniformly spread across every millisecond. Affinity limits where execution can occur; the host can still have competing work.

The code example's `cpu_ceiling` takes the minimum of an allowed-CPU bound and supplied quota/period bounds. A child budget of two CPU-seconds per second beneath an ancestor budget of one-half is capped by the latter; adding the two numbers would invent capacity. This is an idealized long-run ceiling, not a simulation of bursts, throttling periods, sibling contention, realtime classes or actual cgroup admission.

Memory controls have different roles: `memory.high` applies pressure and throttling, while `memory.max` is a hard boundary whose reclaim/failure behavior can lead to cgroup OOM. Swap has separate controls, and memory charging includes more than a language heap. The pids controller limits task creation, including threads counted by the controller, rather than only the count printed by an application process list. I/O controls also depend on the backing-device and accounting path.

VM scheduling adds a guest scheduler on top of host vCPU scheduling. Four configured vCPUs do not reserve four physical cores; pinning constrains placement without automatically removing every competing task or device interrupt. Guest steal-time accounting can expose some host scheduling loss where supported, but it is not a complete explanation of all latency. Reason about guest runnable work, host runnable vCPU threads, host limits and device queues separately.

```mermaid
flowchart LR
    A["Runnable guest threads"] --> B["Guest scheduler selects work for vCPUs"]
    B --> C["Host schedules vCPU execution contexts"]
    D["Host affinity and resource controls, if applied"] --> C
    C --> E["Available host CPU execution"]
    F["Competing host work"] --> E
```

Kubernetes adds another policy layer. Requests help placement and allocation; limits influence runtime enforcement, with CPU throttling and memory failure behaviors that differ. Do not convert every request into a dedicated physical allocation or assume every memory overage produces an immediate kill. The current [resource-management documentation](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) explains these distinctions and version-dependent features.

## Images, writable layers and persistent data have separate lifetimes

An image packages filesystem changes and execution metadata; it does not normally contain a running kernel. OCI layers describe changesets with rules for replacement and whiteouts. Applying them is not equivalent to blindly extracting arbitrary tar archives over one another. The [OCI layer specification](https://raw.githubusercontent.com/opencontainers/image-spec/main/layer.md) defines the changeset semantics.

OverlayFS can combine lower layers with an upper writable layer and a merged view. Modifying a lower-backed object can trigger copy-up; whiteouts and opaque directories hide lower entries. Optional metadata-only copy-up changes when data copying occurs. The [kernel OverlayFS documentation](https://docs.kernel.org/filesystems/overlayfs.html) describes these cases. OverlayFS is one storage mechanism, not a required part of the definition of a container.

```mermaid
flowchart LR
    A["Image / lower changesets"] --> B["Merged container view"]
    C["Container writable layer"] --> B
    D["Mounted persistent volume"] --> B
    B --> E["Remove and recreate container"]
    E --> F["New writable layer; old layer lifecycle handled by runtime"]
    E --> G["Volume lifecycle follows separate storage policy"]
```

Restarting the same container does not normally mean deleting its writable layer. Removing and recreating a container is a different lifecycle action; an orchestrator can perform that replacement even if the user experiences it as a restart. Volumes retain data independently of a particular container's writable layer, but they can still be deleted by explicit policy or operational action. Docker's [volume documentation](https://docs.docker.com/engine/storage/volumes/) establishes that separation.

Persistence also does not mean backup, replication or application-consistent recovery. A volume can survive process replacement while retaining corrupted data, an incorrect migration or a host failure domain. Database ordering and recovery still depend on [[os-file-systems]] and [[databases-transactions-acid]]. A read-only root filesystem likewise does not make every mounted volume or network destination read-only.

On macOS, Docker Desktop uses a Linux VM for Linux containers and currently documents multiple VMM options, including Docker VMM and Apple's Virtualization framework. Windows options include WSL 2 and Hyper-V, depending on the selected product mode and platform. The [current VMM documentation](https://docs.docker.com/desktop/features/vmm/) is more useful than assuming every Mac still uses a legacy HyperKit path. Host-shared directories, VM disks and native Linux volumes have different I/O paths that need actual measurement.

## Isolation depends on exposed authority and implementation

A separate guest kernel changes the attack boundary, but neither “VM” nor “container” means complete isolation from every host resource or side channel. A privileged device backend, exposed management socket, writable host mount or vulnerable shared component can defeat the intended boundary. Compare the authority actually exposed, the threat being contained, the patching model and recovery procedure.

Linux capabilities split traditional root privileges into separate authorities. Seccomp filters selected system-call behavior; LSM policies can constrain additional actions. These mechanisms complement namespace and resource controls rather than being interchangeable. Read [capabilities](https://man7.org/linux/man-pages/man7/capabilities.7.html), [seccomp](https://man7.org/linux/man-pages/man2/seccomp.2.html) and Kubernetes' [kernel security constraints](https://kubernetes.io/docs/concepts/security/linux-kernel-security-constraints/) for their scopes.

An application UID change does not revoke a mounted runtime-management socket or make an overprivileged service account safe. Docker's [`--privileged` and runtime options](https://docs.docker.com/engine/containers/run/) alter capabilities, devices and other controls; their effect must be reviewed as a configuration change. Avoid a universal rule that code from the same organization is automatically safe in any shared-kernel container, or that every tenant separation requires the same product.

MicroVMs reduce a virtual machine's device and management surface for a particular use case. Firecracker uses KVM and a deliberately constrained device model; its [design](https://raw.githubusercontent.com/firecracker-microvm/firecracker/main/docs/design.md), [jailer](https://raw.githubusercontent.com/firecracker-microvm/firecracker/main/docs/jailer.md) and [production host guidance](https://raw.githubusercontent.com/firecracker-microvm/firecracker/main/docs/prod-host-setup.md) describe additional responsibilities. “Micro” is not proof of container-equivalent startup, memory use or universal compatibility.

gVisor takes another approach with an application kernel that mediates workload system calls; it is not merely a syscall filter or a synonym for a conventional VM. Its [architecture guide](https://gvisor.dev/docs/architecture_guide/intro/) explains the interception and host interactions. Evaluate compatibility and performance against the actual workload. Kubernetes [RuntimeClass](https://kubernetes.io/docs/concepts/containers/runtime-class/) selects configured runtime handlers; the resource does not by itself install a stronger backend or prove its node configuration.

Confidential-computing guests add another trust question: what evidence can a guest or verifier obtain about the execution environment? Linux documents guest interfaces for [SEV-SNP reports](https://docs.kernel.org/virt/coco/sev-guest.html) and [TDX reports](https://docs.kernel.org/virt/coco/tdx-guest.html). Retrieving a report is not a complete verifier: trust roots, freshness, expected measurements, policy and secret release still need a defined protocol. These interfaces were source-checked, not executed on attestation hardware here.

## Configuration validation is one stage of evidence

The [native Swift program](examples/virtualization_configuration.swift) validates Apple's `VZVirtualMachineConfiguration` without constructing or starting a VM. The [runner](examples/check_virtualization_configuration.py) first runs an executable without the virtualization entitlement, observes refusal, then ad-hoc signs only that temporary executable with the required entitlement and tests the configuration again. It does not access a signing identity or change a global security setting.

The final run checks the framework's CPU and memory bounds, validates a baseline, rejects zero and excessive vCPU counts, rejects zero and non-MiB-aligned memory, rejects a missing bootloader, and validates the restored baseline. It confirms that no disk or network device is attached. The runs cover eleven distinct conditions across thirteen assertions because the two bound checks repeat in the runs without and with the virtualization entitlement.

The baseline points to a deliberately nonbootable placeholder file. Configuration validation still succeeds. This is the useful counterexample: validation of configuration constraints does not establish a valid guest kernel, successful boot, application health, isolation or performance. The framework's queried minimum of 4 MiB is an API constraint in this environment, not a useful Linux memory recommendation. The documented [configuration API](https://developer.apple.com/documentation/virtualization/vzvirtualmachineconfiguration) and [`validate` contract](https://developer.apple.com/documentation/virtualization/vzvirtualmachineconfiguration/validate%28%29) were checked through their official documentation JSON and current local SDK header; the reader pages themselves are JavaScript shells.

From this chapter's directory:

```bash
python3 -m unittest discover -s examples -p 'test_virtualization_models.py' -v
python3 examples/check_virtualization_configuration.py
```

The 31 standard-library tests cover nested translations and permission stages, UID ranges and gaps, and hierarchical CPU ceilings. The native configuration checks run under Apple Swift 6.4/macOS ARM64. The [verification record](../../900-system/_audits/virtualization-checks-2026-10-30.json) retains runtime versions, SDK evidence, source receipts and cleanup. No guest OS, Linux namespace/cgroup isolation, confidential-computing hardware, migration or comparative benchmark is exercised by these checks.

## Choose and operate the boundary the workload needs

For a deployment decision, identify the required kernel and instruction-set compatibility, the code's trust level, device and filesystem needs, resource accounting and operational ownership. Then evaluate packaging, runtime isolation and orchestration separately. A managed service, one VM, containers inside VMs or a specialized sandbox can each fit a concrete requirement; a service-count threshold cannot make that decision.

Measure startup through application readiness, including image distribution, disk attachment, guest initialization, runtime warmup and dependency checks. Measure steady-state latency under contention as well as throughput and memory residency. A “bare metal” process still has OS, library, security and device costs, so treating it as zero-overhead while assigning a universal VM percentage obscures the comparison.

Capacity and cost should include provisioned and consumed resources, image and writable storage, backups, network transfer, licenses and the effort to patch and recover the environment. Provider billing may bundle several of those components. Compare actual workload traces and current deployment-specific prices rather than claiming a container saves a fixed amount merely because it shares a kernel.

Snapshots and migration add state compatibility and identity concerns. A restored memory image can contain secrets, open protocol state and random-generator state that should not be duplicated across independent instances. Firecracker's [snapshot guidance](https://raw.githubusercontent.com/firecracker-microvm/firecracker/main/docs/snapshotting/snapshot-support.md) explicitly discusses uniqueness and repeated restoration. A filesystem snapshot, VM memory snapshot, database backup and reproducible image solve different recovery problems.

For AI-generated code or agent tools, the process running a command, its VM or container, its mounted data and its outbound credentials form one execution context. Isolation does not revoke credentials the workload legitimately receives. Pair the chosen runtime boundary with explicit data access, bounded resource use, cancellation and cleanup, and evidence that the intended result occurred. Continue through [[docker-for-developers]] and [[kubernetes-basics]] for deployment workflows, returning to this chapter whenever a tool's label hides the kernel, authority or resource contract underneath it.
