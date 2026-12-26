---
title: "Docker for Developers: Images, Processes, and Runtime Contracts"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - tools/docker
  - infrastructure/containers
  - type/concept
  - level/intermediate
related:
  - "ci-cd-pipelines.md"
  - "kubernetes-basics.md"
  - "../architecture/microservices-vs-monolith.md"
prerequisites:
  - "git-workflows.md"
  - "ci-cd-pipelines.md"
---

# Docker for Developers: Images, Processes, and Runtime Contracts

A program depends on more than its source files. It needs an interpreter or compiled binary, libraries, configuration, permissions and operating-system behavior. A container image packages selected userspace files and execution defaults so that another compatible runtime can start the application with those inputs. That reduces a large class of environment differences. It does not package an arbitrary host kernel, guarantee identical behavior on every CPU, or make external services and data reproducible.

The useful question is therefore not whether an application is “Dockerized,” but which inputs and boundaries the image and runtime establish. Establish the image identity, trace the process that receives a stop signal, and locate both writable data and readable secrets. Then determine which action follows an unhealthy result. This chapter answers those questions using a small, actually executed application rather than an unverified production Dockerfile.

You need basic shell commands, files, processes and HTTP. [Ci Cd Pipelines](ci-cd-pipelines.md) explains why an artifact's identity matters, and [Networking Overview](../networking/01-fundamentals/networking-overview.md) develops networking vocabulary. The [complete local exercise](examples/container_runtime_contract.py) builds and runs the linked fixture on an explicitly selected Docker context. Kubernetes is a later layer of orchestration, not a prerequisite for learning containers.

## Client, daemon, image, and container

The [Docker overview](https://docs.docker.com/get-started/docker-overview/) distinguishes the client interface, daemon, images, containers and registries. The CLI sends requests to an engine endpoint selected by context or other configuration. A local CLI can control a remote engine, so a command's resource effects are not determined by the directory in which the CLI runs. Inspect the intended endpoint before creating or deleting resources.

An image describes a filesystem and configuration. A container object combines an image with runtime configuration, its own identity and, typically, a writable filesystem layer. A container can exist while stopped. Starting it launches its configured process; when that main process exits, the container normally stops. Removing the container and creating another from the same image is different from restarting the existing container.

Linux containers use the kernel of the Linux system on which they run. On a Mac, that is ordinarily a Linux VM supplied by a local runtime such as Docker Desktop or Colima. The application image does not turn into a native macOS process. Windows containers have their own platform requirements; the Linux mechanisms discussed here should not be generalized to every container implementation.

```mermaid
flowchart TB
    CLI[Developer CLI on macOS] --> API[Engine API in Linux VM]
    API --> A[Application container processes]
    API --> B[Other container processes]
    A --> K[Shared Linux guest kernel]
    B --> K
    K --> VM[VM and physical host resources]
```

The VM boundary and container boundaries are separate. A container has no private Linux kernel merely because it has a different process namespace. Likewise, engine access can be highly privileged: giving an application the daemon socket is a different trust decision from letting it access an HTTP service. See [Docker's security model](https://docs.docker.com/engine/security/) before treating the engine API as an ordinary application dependency.

## Image identity and the content graph

A tag is a reference that can move. `python:3.14-slim` selects a version family, but its publisher can rebuild that tag with updated dependencies. A more specific patch tag is still a tag. A digest identifies particular content, so the exercise resolves the pulled base to a digest and supplies that reference to the build. Updating the pin is then an explicit input change, not a reason to stop receiving security updates indefinitely.

An [OCI image manifest](https://github.com/opencontainers/image-spec/blob/main/manifest.md) references configuration and ordered layer descriptors. A multi-platform index can reference different manifests for different platforms. The [configuration](https://github.com/opencontainers/image-spec/blob/main/config.md) records execution defaults and root-filesystem information. Config identity, manifest identity, index identity and individual layer identities refer to different content; do not interchange them because they all look like hashes.

A filesystem layer is a changeset. Applying successive changesets constructs the visible image filesystem. Metadata instructions such as a command or exposed port need not create a new filesystem layer. The exercise inspects the saved image configuration and observes history entries marked as empty layers, so the rule “every Dockerfile instruction adds filesystem bytes” would be misleading.

[OCI layer semantics](https://raw.githubusercontent.com/opencontainers/image-spec/main/layer.md) include whiteouts that remove a lower-layer path from the merged view. The older bytes can still exist in the lower layer. The exercise copies a fake secret and deletes it in a later instruction: the running container cannot see the file, but its saved image still contains the marker. Deleting sensitive material later in a build is not equivalent to keeping it out of the image.

```mermaid
flowchart LR
    L[Earlier layer contains copied file] --> W[Later layer records deletion]
    W --> V[Merged filesystem hides path]
    L --> S[Saved image retains earlier bytes]
    V --> C[Runtime lookup sees no file]
    S --> F[Layer inspection can recover marker]
```

The native check uses Docker's saved-image archive format; it is not a general OCI registry validator. It supports the specific lesson about retained layer bytes. Content integrity also does not establish producer identity or safe application behavior. [Ci Cd Pipelines](ci-cd-pipelines.md) separates those provenance and verification contracts.

## Isolation and resource controls are configured properties

| Mechanism | What it can establish | What to inspect separately |
|---|---|---|
| Namespaces | Separate views of processes, mounts, networking or other kernel resources | Which namespaces are used or shared, and which host resources remain accessible |
| cgroups | Accounting and supported resource controls for a process group | Effective memory/CPU settings, kernel support, pressure and host-wide resource limits |
| User/group identity and mapping | Process identity and optional mapping into another user namespace | Filesystem ownership, daemon mode, subordinate IDs and mounted-file access |
| Capabilities, seccomp and security modules | Restrictions on privileged operations and system calls | Effective policy, added capabilities, privileged mode and application requirements |
| Filesystem mounts | Declared read-only and writable paths | Bind/volume ownership, sensitive host paths, secret exposure and persistence |

A PID namespace changes process visibility and numbering; a mount namespace changes a mount view. They do not mean the process can see nothing outside its application directory under every configuration. Sharing host namespaces or mounting host directories changes the boundary. [Seccomp profiles](https://docs.docker.com/engine/security/seccomp/) restrict selected system calls, while capabilities and other policies govern different operations. None alone proves resistance to every kernel vulnerability or hostile workload.

Running the application as a non-root user reduces its ordinary authority. It is distinct from [rootless engine operation](https://docs.docker.com/engine/security/rootless/) and [user-namespace remapping](https://docs.docker.com/engine/security/userns-remap/). Root inside a container does not automatically map to a different host UID in every engine configuration. Conversely, mapped or rootless execution does not remove every resource or filesystem concern. Inspect the actual configuration instead of treating the word “container” as a complete security policy.

[Resource constraints](https://docs.docker.com/engine/containers/resource_constraints/) need explicit configuration; containers are not automatically given a useful memory ceiling. A CPU quota such as half a CPU describes permitted compute time over scheduling periods, not a dedicated half-core or fixed latency. A memory limit can cause allocation failure or process termination. It does not guarantee that no combination of kernel memory, other workloads or configuration can exhaust the host.

The exercise checks a non-root PID 1, an empty effective capability set, configured memory/CPU limits and a read-only root filesystem. Even an explicitly root exec cannot write to the tested read-only application path. It does not attempt a hostile escape or exhaust the VM to prove a host-OOM claim. [Os Virtualization](../../100-foundations/operating-systems/os-virtualization.md) and [Performance Optimization](../architecture/performance-optimization.md) connect isolation to operating-system and capacity reasoning.

## A small Dockerfile whose behavior is exercised

The [fixture application](examples/container-lab/app.py) uses Python's standard-library HTTP server for teaching. It exposes health, process identity and a file-backed counter. It is single-threaded, unauthenticated and local in purpose; the counter is not a transactional database. For a production Python service, choose the application's actual server interface and lifecycle. [FastAPI's deployment documentation](https://fastapi.tiangolo.com/deployment/manually/) describes its ASGI server requirements; a generic WSGI command cannot be assumed to serve every Flask and FastAPI application interchangeably.

The fixture's [Dockerfile](examples/container-lab/Dockerfile) is reproduced below. `BASE` is supplied as a resolved image reference. Its first stage compiles the source to check Python syntax and requires an ephemeral fake build-secret mount. The final stage copies only the application, configures its user and defines the health command using Python, which is actually installed.

```dockerfile
# syntax=docker/dockerfile:1
ARG BASE
FROM ${BASE} AS checked
WORKDIR /src
COPY . .
RUN python -m py_compile app.py
RUN --mount=type=secret,id=fixture_key,required=true test -s /run/secrets/fixture_key

FROM ${BASE} AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN mkdir /data && chown 65532:65532 /data
COPY --from=checked --chown=65532:65532 /src/app.py /app/app.py
USER 65532:65532
EXPOSE 8000
HEALTHCHECK --interval=1s --timeout=2s --start-period=2s --retries=2 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=1).close()"]
CMD ["python", "/app/app.py"]
```

[Multi-stage builds](https://docs.docker.com/build/building/multi-stage/) let the final stage select outputs from earlier stages. They do not promise a fixed size reduction or automatically remove needed runtime libraries. A native dependency may require shared libraries in the runtime image. A copied virtual environment also depends on compatible interpreter, ABI and installation paths. Copying packages from a root-only user-install directory into another user's home is not a universal packaging solution.

For an application with third-party dependencies, establish a lock/integrity policy, install or build appropriate wheels in a compatible stage, and test the actual runtime imports and entry point. Keep dependency inputs separate from frequently changing source where that helps caching. The standard-library fixture avoids package downloads so its checks can isolate the mechanisms rather than pretend to certify a particular production framework stack.

## Build context, cache, and reproducibility

The [build context](https://docs.docker.com/build/concepts/context/) supplies files available to instructions such as `COPY`. It is not every file on the client's machine. The fixture [`.dockerignore`](examples/container-lab/.dockerignore) excludes `.env`, Git metadata and generated files. Its checked stage receives an ordinary marker file but not the excluded `.env` fixture. Copying only selected outputs into the final stage is a second boundary, not a reason to ignore unnecessary context transfer.

[Cache invalidation rules](https://docs.docker.com/build/cache/invalidation/) depend on the instruction and relevant inputs. Ordering stable dependency inputs before frequently changing source can avoid repeating expensive work. That does not make every cache hit semantically correct: external package indexes or remote downloads can change without a matching source-file change. Build-secret contents are not ordinary cache-key inputs, so use an explicit non-secret input when an output change must invalidate a cached instruction.

The exercise first builds without instruction-cache reuse, then repeats the unchanged build and checks cache reuse and the same local image ID. This is an observed result for its inputs and engine. It is not a guarantee of byte-identical builds across all toolchains, timestamps, platforms and remote inputs. The frontend reference in `# syntax=...` is also an input; pin or otherwise control it when the build policy requires that degree of reproducibility.

For Debian-based images, combine a needed package-index update and installation in the appropriate instruction, install only required packages and remove disposable index files before that instruction finishes. Removing a file in a later layer does not remove its earlier bytes. Exact image sizes and savings depend on content and compression; neither `slim` nor `alpine` specifies a universal byte count. Alpine's musl environment can also affect binary compatibility. Select and test the base for the workload rather than ranking it solely by download size.

## Build secrets and runtime secrets have different owners

[Build secret mounts](https://docs.docker.com/build/building/secrets/) expose a secret to a selected build instruction without making it an ordinary image input file or environment instruction. The process can still copy or log the secret, so the build code remains part of the trust boundary. The fixture checks that the required mount is nonempty, then verifies that the mount path and fake marker are absent from both checked and runtime saved images. It uses no actual credentials.

Runtime configuration is supplied when creating or starting a workload. An environment variable is convenient, but it can be exposed through inspection, logs, process handling or application behavior to principals with sufficient access. A runtime secret file or external secret service has its own access, mount and rotation rules. Moving a password from a Dockerfile into a shell command is not automatically a complete secret-management design.

[Compose secret support](https://docs.docker.com/compose/how-tos/use-secrets/) can mount selected secret files into services. Local file-backed use does not turn the source file into an encrypted remote vault. Keep the source, permissions, consuming user and rotation behavior explicit. Do not bake a real secret into an image and rely on a later deletion, an unset variable or an image tag change to revoke it. Credential revocation is a separate operation.

## Process lifetime, signals, and health

The fixture uses exec-form `CMD`, so Python is the main container process rather than a shell wrapper inserted by that instruction. A wrapper can affect signal delivery and child reaping unless it deliberately handles or forwards them. Applications that spawn children may need an appropriate init/reaping strategy. A shell exiting, a backgrounded service or a completed command can explain why a container stops immediately.

[Container stop](https://docs.docker.com/reference/cli/docker/container/stop/) uses the configured stop signal and timeout, followed by forceful termination if needed. The fixture installs a SIGTERM handler, closes its listener and exits successfully within the tested timeout. This is actual application behavior, not an assumption that any PID 1 automatically performs correct cleanup. A production workload also needs policies for in-flight requests, transactions and partially completed external effects.

A Docker `HEALTHCHECK` runs a command whose exit status contributes to health state. The executable must exist in the image, its path must be correct and the check must represent the intended condition. The fixture uses Python rather than an uninstalled `curl`, then deliberately changes health to fail. The container remains running and its restart count remains zero. Health state alone is not an automatic restart policy; [restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/) address process/container termination conditions.

Readiness, liveness and startup can require different conditions. A successful TCP connection may establish a listening socket without proving that the service can perform a useful authorized operation. Conversely, making liveness depend on every remote service can cause destructive restart loops. [Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) have their own configured roles and actions; do not substitute a Docker health result for that orchestration policy. See [Kubernetes Basics](kubernetes-basics.md) for the next layer.

## Writable layers, volumes, and bind mounts

[Docker storage](https://docs.docker.com/engine/storage/) separates the container writable layer from mounted storage. A stop/start can preserve that container's layer, while replacing the container creates a different layer. A [named volume](https://docs.docker.com/engine/storage/volumes/) has a lifecycle independent of one container and can preserve data across replacement. The fixture posts a counter increment, removes the container, creates a replacement with the same volume and reads the retained value.

Persistence through replacement is not backup, replication or crash-consistent durability. A volume can still be deleted, corrupted or attached under the wrong ownership. The file counter does not coordinate concurrent writers or implement database transactions. [Databases Fundamentals Complete](../databases/databases-fundamentals-complete.md) and [Databases Backup Recovery](../databases/databases-backup-recovery.md) explain the stronger guarantees an application may need.

A bind mount exposes a selected daemon-host path; it can hide files originally present at that container path. When the daemon runs remotely or in a VM, the relevant host and path-sharing mechanism matter. Do not assume that a CLI-side path is available to every engine. Read-only mounts narrow permitted writes, but the host files and identities still require an access policy. Use temporary filesystems for genuinely disposable writable data and identify who removes persistent state.

## Networking and a health-conditioned Compose dependency

Listening on container `127.0.0.1` differs from listening on its network interface, and container-local `localhost` does not identify another service. Publishing a port maps a host binding to a container port; `EXPOSE` records metadata and does not itself create that published binding. The fixture listens on `0.0.0.0` inside its container and uses a dynamically assigned host port with an explicit loopback binding.

[Port-publishing documentation](https://docs.docker.com/engine/network/port-publishing/) explains binding and routing details, including a same-L2 reachability caveat for localhost-published ports on releases older than 28.0.0. The local test records the binding and verifies the owned host-loopback path; it is not a general firewall or LAN-isolation certification. Its tested engine version is recorded rather than presented as the latest release.

The [complete Compose file](examples/container-lab/compose.yaml) runs the app with its volume, read-only root filesystem, writable temporary space, limits and a separate one-shot HTTP probe. The probe uses the service name `app` and waits on `condition: service_healthy`. [Compose startup ordering](https://docs.docker.com/compose/how-tos/startup-order/) supports that condition as well as ordinary started and successfully completed dependencies. Saying `depends_on` can never wait for readiness would be incorrect.

The experiment verifies that the probe exits successfully and starts after an actual successful application healthcheck. It parses the engine's timestamps as datetimes; comparing differently formatted timestamp strings is insufficient. Startup ordering is not continuous application-level dependency recovery. The application still needs appropriate reconnect, retry and failure behavior if a dependency fails later. [Architecture Resilience Patterns](../architecture/architecture-resilience-patterns.md) develops those policies.

Current Compose uses the Compose specification; the top-level [legacy `version` field](https://docs.docker.com/reference/compose-file/version-and-name/) is obsolete. A local development bind mount can also hide the application files baked into an image, so test the production artifact without that override. Development hot reload and reproducible deployment are different configurations with different purposes.

## Docker, Podman, containerd, and Kubernetes

| Component or interface | Its role | A useful compatibility question |
|---|---|---|
| Docker Engine and build tooling | Build, distribute and run images through Docker's interfaces | Which platform, engine endpoint, builder and runtime configuration were used? |
| Podman | Container management with its own execution model and optional API service | Does a tool depend on a specific Docker API behavior, socket or privilege model? |
| containerd or CRI-O with CRI support | Supply Kubernetes-compatible container runtime interfaces in supported configurations | Is the required CRI plugin/interface enabled and compatible with the node? |
| OCI runtime interface | Describes execution configuration and lifecycle at a lower boundary | Which runtime and isolation mechanisms actually enforce the declared configuration? |

[Podman's API service](https://docs.podman.io/en/latest/markdown/podman-system-service.1.html) documents a Docker-compatible API layer and a native API; that does not make Podman itself an interchangeable Kubernetes CRI endpoint. The [OCI runtime specification](https://github.com/opencontainers/runtime-spec/blob/main/config.md) and [Kubernetes runtime documentation](https://kubernetes.io/docs/setup/production-environment/container-runtimes/) describe different interfaces. Rootless support and daemon architecture are relevant properties, not universal safety rankings.

Kubernetes removed its in-tree dockershim integration, rather than banning images built with Docker. The [dockershim FAQ](https://kubernetes.io/blog/2022/02/17/dockershim-faq/) explicitly distinguishes runtime integration from image compatibility. Actual node/runtime support and application behavior still require verification. Avoid unsourced market-share percentages or startup-time rankings as a substitute for those contracts.

## Run the local experiments and clean up what you own

Choose an explicitly intended disposable Docker context. The following setup resolves a chosen supported Python image family to the content reference observed by that engine; it is not a universal recommendation that this family is newest or best:

```bash
export LAB_CONTEXT=your-disposable-context
docker --context "$LAB_CONTEXT" pull python:3.14-slim
BASE_REF=$(docker --context "$LAB_CONTEXT" image inspect python:3.14-slim --format '{{index .RepoDigests 0}}')
python3 300-systems/devops/examples/container_runtime_contract.py --context "$LAB_CONTEXT" --base "$BASE_REF"
```

The runner supplies fake secrets and unique resource names, builds the actual Dockerfile, inspects saved images and exercises runtime and Compose behavior. It removes only its own project containers, volumes and image tags. It does not switch the active context, prune other resources, push images or use cloud credentials. The review used a separately created temporary Colima profile, then removed that profile after the checks.

Twenty-four native checks passed on Linux arm64 with Docker Engine 27.4.0, Compose 2.39.1 and the resolved base's Python 3.14.10. They cover cache reuse, context exclusion, build-secret absence, retained deleted bytes, metadata-only history, mutable tags, user/PID/capabilities, configured limits, read-only storage, loopback reachability, signal handling, volume persistence, unhealthy behavior and health-conditioned startup. These results do not establish multi-platform execution, rootless behavior, hostile isolation or production server readiness.

For ordinary diagnosis, inspect the intended container's state, logs, mounts, effective command, published bindings and resource configuration. If a process exits immediately, check its actual exit code and entry point. If changed code is absent, distinguish a cached build, excluded context and a bind mount hiding the image. If storage fills, identify its owner and retention policy before deletion. Broad prune commands are inappropriate cleanup for one exercise in a shared engine.

As practice, predict whether a file survives a restart, replacement or volume deletion; explain why deleting a copied secret does not remove its earlier layer; and show which extra assumptions are needed to run the same image on another CPU or kernel. Then trace how the tested artifact, runtime configuration and persistent data reach a deployment. Continue to [Infrastructure As Code](infrastructure-as-code.md), [Kubernetes Basics](kubernetes-basics.md), [Gitops Argocd Flux](gitops-argocd-flux.md) and [Observability](observability.md) for provisioning, orchestration, reconciliation and operation.
