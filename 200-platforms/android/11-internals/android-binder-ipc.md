---
title: "Android Binder IPC: contracts, threads, identity, and failure"
aliases:
  - "Android Binder IPC"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
lang: en
status: reviewed
cs-foundations:
  - ipc-mechanisms
  - client-server
  - proxy-pattern
  - memory-mapping
  - capability-security
  - serialization
related:
  - "[[android-architecture]]"
  - "[[android-kernel-extensions]]"
  - "[[android-system-services]]"
  - "[[android-activitythread-internals]]"
  - "[[android-service-internals]]"
  - "[[android-app-components]]"
  - "[[android-app-startup-performance]]"
  - "[[android-process-memory]]"
  - "[[android-context-internals]]"
  - "[[os-processes-threads]]"
prerequisites:
  - "[[android-architecture]]"
  - "[[android-app-components]]"
  - "[[os-processes-threads]]"
primary_sources:
  - title: "Binder overview"
    url: "https://source.android.com/docs/core/architecture/ipc/binder-overview"
    accessed: 2026-11-06
  - title: "Binder threading model"
    url: "https://source.android.com/docs/core/architecture/ipc/binder-threading"
    accessed: 2026-11-06
  - title: "AIDL overview"
    url: "https://developer.android.com/develop/background-work/services/aidl"
    accessed: 2026-11-06
  - title: "Stable AIDL"
    url: "https://source.android.com/docs/core/architecture/aidl/stable-aidl"
    accessed: 2026-11-06
tags:
  - topic/android
  - topic/binder
  - topic/ipc
  - topic/internals
  - type/deep-dive
  - level/advanced
reading_time: 27
difficulty: 8
---

# Android Binder IPC: contracts, threads, identity, and failure

An Android app asks a system service to open a camera. The call looks like an ordinary method call in source, yet the service may live in another process with another address space, lifecycle, security identity, and thread pool. Binder lets Android present a typed call-like interface over that boundary. It does not erase the boundary: a call can block, fail, be rejected, execute concurrently, or outlive the caller’s assumptions.

This chapter follows that call from interface definition to kernel delivery, then focuses on the design questions that make IPC safe: **what crosses the boundary, which thread runs it, whose identity is checked, and what happens when either process stops existing?** We will use AIDL for the public contract and the Binder driver as the transport, keeping those layers distinct.

**Prerequisites:** processes have separate address spaces; a file descriptor is a process-local reference to a kernel object; a service interface defines allowed operations. Review [[android-architecture]], [[android-app-components]], and [[os-processes-threads]] first.

## First ask whether there is a process boundary

A bound service can return an `IBinder`. If the service and client run in the same process, a local Binder can expose a local interface; a method call may be an ordinary in-process call. If they run in different processes, the client receives a proxy, arguments are marshalled, and a Binder transaction is delivered to the service process. A service can run remotely with an `android:process` declaration, but that process separation does not itself make the service accessible to other apps. Export rules and permissions still matter.

This is the first counterexample to the phrase “AIDL always means remote.” AIDL gives client and service a generated contract. Whether a particular call uses a remote transaction depends on the object and process arrangement. The local path has no kernel IPC transaction, no remote caller UID, and no Binder thread-pool dispatch. Test both paths when the design permits them; a same-process demo can hide thread and identity assumptions that appear only remotely.

A useful mental model is **local code may be direct; remote code is a protocol**. The protocol has a method name/code, a typed argument schema, a caller, a target object, a transport result, and a lifetime. Network RPC has analogous ideas but different transport, trust, and retry properties. Binder is device-local IPC, not a substitute for an HTTP API between machines. See [[android-architecture]] for the larger call path and [[android-service-internals]] for the app-service lifecycle.

```mermaid
flowchart LR
  Client[Client code] --> Interface[Generated AIDL interface]
  Interface -->|same process| Local[Local implementation call]
  Interface -->|different process| Proxy[Proxy marshals request]
  Proxy --> Driver[Binder driver]
  Driver --> Stub[Remote Stub]
  Stub --> Service[Service method]
```

Only the remote branch crosses the Binder driver. The same Java or Kotlin method signature does not prove which branch was used at runtime.

## The path of a remote transaction

Assume process A holds a proxy for an object hosted in process B. The generated proxy writes the method code and arguments into a `Parcel`, then asks the Binder framework to transact. The kernel driver identifies the target Binder node, transfers transaction data into the receiving process’s Binder-mapped buffer, and wakes an eligible Binder thread. The generated stub decodes the request and invokes the implementation. For a synchronous method, the result or exception is marshalled into a reply, which returns to the caller.

```mermaid
sequenceDiagram
  participant A as Client process
  participant P as Generated proxy
  participant K as Binder driver
  participant T as Binder thread in service
  participant S as Generated Stub / service
  A->>P: Call typed method
  P->>P: Encode method code and arguments
  P->>K: Submit transaction
  K->>T: Deliver to target process
  T->>S: Decode and invoke implementation
  S-->>T: Return value or exception
  T-->>K: Submit reply
  K-->>P: Wake waiting caller
  P-->>A: Return or throw
```

The sequence is a conceptual path, not a promise that each framework version uses an identical internal call chain or scheduling policy. The stable learning point is the boundary: the caller and callee do not share ordinary pointers or an execution stack. A synchronous call can wait for work in another process, and failures at that boundary are part of the API’s behavior.

Binder uses a kernel driver and per-process mapped transaction memory. For a normal transaction, the driver copies the encoded transaction into the target’s mapped buffer; this does not make Binder a universal zero-copy channel. The kernel also tracks Binder object references and can translate local Binder objects, handles, and file descriptors into references meaningful to the receiver. Large media payloads should generally use a suitable shared-buffer contract, not be embedded repeatedly in ordinary RPC arguments; see [[android-kernel-extensions]] for DMA-BUF and the kernel boundary.

The caller’s `Parcel` is not a durable storage format. It is an IPC transport representation whose implementation can change. Use stable files, a database, or a deliberately versioned external encoding for persistence. Binder calls are often cheap enough to be common inside the platform, but “local device” does not mean “free”: serialization, copies, wakeups, thread scheduling, contention, and the service’s own work all contribute.

## AIDL describes the methods and data contract

Android Interface Definition Language (AIDL) declares methods and the data types that cross Binder. The Android build tools generate interface code for supported backends. For an app, Java-facing generated code can also be used from Kotlin. The backend and build setup matter; platform C++/NDK and Rust backends have distinct types and threading APIs. Stable AIDL adds versioned, compatibility-checked interface rules for supported platform/vendor boundaries. An ordinary app’s `.aidl` file is not automatically a Stable AIDL contract.

The small example below is a real two-process app. The service is private to the app but placed in a separate process, so the generated call crosses Binder without opening the service to unrelated packages. The interface, service and client are built together in the checked companion sample.

### 1. Define the interface

```aidl
package com.example.binderlab;

interface ICounter {
    int increment(int amount);
    int getValue();
}
```

The method returns an `int` so the client can display the new value. AIDL defines the transport contract; it does not make the service implementation thread-safe, idempotent, authorized, or durable.

### 2. Implement the service

```java
package com.example.binderlab;

import android.app.Service;
import android.content.Intent;
import android.os.IBinder;

public final class CounterService extends Service {
    private final Object lock = new Object();
    private int value;

    private final ICounter.Stub binder = new ICounter.Stub() {
        @Override
        public int increment(int amount) {
            synchronized (lock) {
                value += amount;
                return value;
            }
        }

        @Override
        public int getValue() {
            synchronized (lock) {
                return value;
            }
        }
    };

    @Override
    public IBinder onBind(Intent intent) {
        return binder;
    }
}
```

A remote AIDL method runs on a Binder thread, not automatically on the UI thread. Multiple requests can be handled concurrently. The `synchronized` block protects the mutable counter; it is not needed because Binder serializes all method calls—it does not. Keep the critical section short and avoid calling back into another service while holding the lock.

### 3. Declare a private remote process

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
        <service
            android:name=".CounterService"
            android:process=":counter"
            android:exported="false" />
    </application>
</manifest>
```

The `:counter` suffix requests a process private to this application. `exported="false"` means other applications cannot bind through this manifest entry. The launcher Activity is exported so the user can start it. This is a teaching arrangement: separate process demonstrates the IPC boundary while same-app UID and non-exported service keep the example narrow.

### 4. Call away from the UI thread

```java
package com.example.binderlab;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Bundle;
import android.os.IBinder;
import android.os.RemoteException;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private TextView status;
    private ICounter counter;
    private boolean bound;

    private final ServiceConnection connection = new ServiceConnection() {
        @Override
        public void onServiceConnected(ComponentName name, IBinder service) {
            counter = ICounter.Stub.asInterface(service);
            status.setText("Connected to the :counter process");
        }

        @Override
        public void onServiceDisconnected(ComponentName name) {
            counter = null;
            status.setText("Service process disconnected; bind again if needed");
        }
    };

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        status = new TextView(this);
        Button increment = new Button(this);
        increment.setText("Increment remote counter");
        increment.setOnClickListener(view -> incrementRemotely());
        layout.addView(status);
        layout.addView(increment);
        setContentView(layout);
    }

    @Override
    protected void onStart() {
        super.onStart();
        Intent intent = new Intent(this, CounterService.class);
        bound = bindService(intent, connection, Context.BIND_AUTO_CREATE);
        status.setText(bound ? "Binding…" : "Binding request was rejected");
    }

    @Override
    protected void onStop() {
        if (bound) {
            unbindService(connection);
            bound = false;
            counter = null;
        }
        super.onStop();
    }

    private void incrementRemotely() {
        ICounter target = counter;
        if (target == null) {
            status.setText("Not connected");
            return;
        }
        executor.execute(() -> {
            try {
                int value = target.increment(1);
                runOnUiThread(() -> status.setText("Remote value: " + value));
            } catch (RemoteException failure) {
                runOnUiThread(() -> status.setText("Remote call failed: " + failure));
            }
        });
    }

    @Override
    protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }
}
```

The client binds in `onStart`, clears its reference when disconnected, and unbinds in `onStop`. It submits the synchronous call to a single background executor, then posts the display update to the UI thread. This avoids freezing the screen while waiting for the service; it does not add a timeout, cancellation protocol, durable request, or automatic retry. A production design must decide what reconnecting means and whether a retried operation could be applied twice.

The sample assembles as an APK with the repository’s pinned Gradle wrapper, Android Gradle Plugin 8.13.0 and compile SDK 36. The manifest was decoded to confirm `exported=false` and `process=":counter"`. No emulator or physical-device run is claimed. The checked source is preserved under `900-system/_audits/examples-2026-11-06/android-binder-ipc/`.

## Synchronous calls, threads, and reentrancy

A synchronous Binder call blocks the calling thread until the callee has handled the transaction and a reply is available. That may be acceptable on a worker thread with a bounded task. On a UI thread, an unexpectedly slow service can prevent input handling and drawing; Android’s ANR guidance lists slow synchronous Binder calls as one possible cause. Moving the call off the UI thread is a responsiveness fix, not a latency guarantee or correctness strategy.

The target process needs Binder threads to handle incoming work. AIDL implementations must be safe under concurrent calls. Do not infer “single queue, one thread, calls always arrive in order” unless the exact interface and transaction semantics document that guarantee. AIDL’s official threading guide explains synchronous nesting, reentrancy, thread-pool behavior, and asynchronous transaction serialization. A thread servicing a transaction can make a nested synchronous call; the remote side may call back into the original process before the first call has completed. The call graph can therefore reenter code that appears to be waiting.

This makes lock ordering across processes dangerous. If process A holds lock A while synchronously calling B, and B holds lock B while calling back into A, each side can wait for a lock held by the other. Avoid holding application locks across IPC. Prefer short state transitions: validate and snapshot under a lock, release it before calling out, then reconcile the result under the lock if the operation is still current.

A reply also has a failure contract. The service process may die, the transaction may fail, a remote exception may be returned, or the caller may no longer care about the result. `RemoteException` is not evidence that the operation definitely did nothing: for a mutating request, the caller may not know whether the service committed work before the reply was lost. If retrying is safe only once, pass a stable request identifier and make the service deduplicate that intent, or expose a queryable operation state. This is the same ambiguous-outcome problem that appears in distributed systems, just on one device.

### `oneway` means no synchronous reply

An AIDL method marked `oneway` sends a remote transaction without waiting for the implementation to return a result. It cannot return a value or synchronous exception. Calls from a thread to the same remote Binder object are ordered by the documented AIDL/Binder semantics; asynchronous transactions to one node are serialized by Binder, but that does not mean the whole process has a single global FIFO queue. Other nodes and synchronous work have their own interactions.

There is a crucial local-call counterexample: when the same generated AIDL interface resolves to an implementation in the same process, `oneway` does not magically create a background task. The method call remains synchronous on that local path. Therefore `oneway` is not a UI-thread safety switch. It also does not guarantee that the remote service has completed, persisted, or even processed the request; the target may die or freeze first. Use a callback, flow, or explicit operation-status API when the client needs progress or completion.

## `Parcel`: transport data, not a general serializer

A `Parcel` is a compact representation used to move supported values across Binder. Generated AIDL code handles the method code and supported values; hand-writing `Parcel` operations is usually appropriate only for low-level framework or platform code. Field order and type must match at both ends. A handwritten `Parcelable` that changes its wire layout without compatible versioning can fail or misread data.

Prefer AIDL-supported structured parcelables for platform interfaces that need checked evolution. For an app-to-app protocol you own, evolve both sides together where possible and make optional fields/defaults explicit. Do not assume that adding a field to an arbitrary custom parcelable automatically creates backward compatibility. Treat the request as untrusted input: validate lengths, ranges, enum values, identifiers and nested collections before doing expensive work.

A `Parcel` may contain more than primitive bytes: Binder object references and file descriptors have transport semantics. A passed Binder reference is a way to reach an object, not proof that the receiver is authorized to invoke every method. A file descriptor refers to an open kernel object and has ownership/lifetime rules; use APIs such as `ParcelFileDescriptor` where that is the intended contract. Do not casually marshal a large bitmap or media buffer into a `Bundle` and assume it will scale.

### Transaction-size failures

The Android `TransactionTooLargeException` reference documents a Binder transaction buffer with a limited fixed size (currently 1 MB in that reference), shared by transactions in progress for a process. The practical constraint is not “one universal maximum payload per method”: several outstanding calls can consume the shared budget, and parcel overhead/object metadata also count. The amount safely available to an app can vary with concurrent activity and platform implementation.

When a call fails with this exception, determine which direction was too large—the request or the reply—and inspect the object graph and concurrent requests. Replace bulk payload transport with a file/content URI, streaming, a database key, or a shared-memory/buffer API when appropriate. Keep Binder messages as control messages: identifiers, small parameters, and bounded results. `IBinder.getSuggestedMaxIpcSizeBytes()` is a conservative API hint, not a license to treat the boundary as a payload storage service.

## Caller identity and authorization

During a remote transaction, Binder exposes the Linux UID (and other call context) of the process that initiated the current transaction. A service can use that identity together with signature permissions, service export rules, framework authorization, and its own resource policy. The identity belongs to the current Binder transaction and thread. It is not a field the client can set inside a `Parcel`.

Do not treat `getCallingPid()` as a durable user identity. PIDs are reused and describe a process, not a long-lived principal. Use UID/package/signature and Android’s permission mechanisms according to the policy being enforced; if the framework offers a permission-checked API, prefer it to inventing an authorization protocol. Also account for local Binder calls: there may be no remote caller, so code that assumes every method invocation has a foreign UID can behave differently in local tests.

`clearCallingIdentity()` temporarily changes the identity associated with the current thread to the service process’s identity. That can be necessary when, after validating the caller, a service performs an operation on behalf of itself rather than on behalf of the original caller. Always restore the token in `finally`, and do not clear identity before authorization. Otherwise the service can accidentally replace caller checks with its own more privileged identity.

```java
int callerUid = Binder.getCallingUid();
if (!isAllowed(callerUid, request)) {
    throw new SecurityException("Caller is not allowed");
}

long token = Binder.clearCallingIdentity();
try {
    return performServiceOwnedOperation(request);
} finally {
    Binder.restoreCallingIdentity(token);
}
```

The example shows the ordering, not a complete authorization policy. The service must define `isAllowed` from the actual user, permission, resource and API contract. A Binder reference can be capability-like because possession enables a method call, but permission to reach an object does not eliminate checks inside the object. See [[android-kernel-extensions]] for SELinux and kernel app isolation and [[android-app-components]] for exported component boundaries.

## ServiceManager is a registry for system services, not every Binder call

System processes can publish named Binder services through a ServiceManager context and clients can look them up. This resembles a local name registry: resolve a service name to a Binder reference, then transact on that reference. Service lookup is not repeated for every method call, and ordinary app-bound services commonly pass an `IBinder` through the Android service-binding lifecycle instead. Calling ServiceManager a “DNS server for all Android calls” hides those distinctions.

Android has used different Binder contexts/devices for platform, vendor and older HIDL interactions. AIDL HAL guidance is the current route for new supported HAL interfaces; HIDL is retained mainly for existing compatibility paths. Device/branch details evolve, so do not bake `/dev/binder`, `/dev/hwbinder`, `servicemanager`, or a particular transaction layout into ordinary app code. App developers should use public framework APIs or their bound-service AIDL, not open the Binder device directly.

Stable AIDL is important at boundaries where independently updated components need a tracked API. The interface is structured and versioned, and allowed changes are checked for compatibility. This is a release and build contract, not a guarantee that every arbitrary AIDL interface can evolve without coordination. For current rules, follow the specific Stable AIDL and AIDL HAL documentation instead of copying an old example.

## Process death and remote references

A remote Binder proxy can become unusable when its hosting process dies. `linkToDeath` registers a `DeathRecipient` for a remote Binder’s process; it is useful for noticing that a connection is gone, but it does not restart the process, replay a request, or prove whether an in-flight operation committed. A local Binder has different lifetime behavior because its object lives in the caller’s own process.

A robust client clears stale references on disconnect and re-establishes the binding through the framework. It should avoid unbounded retries and preserve user-visible state independently of the service process. For a mutation, use idempotency keys or queryable state before automatic retry; for a read, decide whether stale data is acceptable. Keep the callback’s synchronization and threading contract explicit, especially if it can arrive after a screen is stopped.

`isBinderAlive()` is only a point-in-time observation; the remote process can die immediately after it returns true. Prefer to make the call and handle `RemoteException` or use a documented death callback, instead of checking liveness and treating that check as a guarantee.

## Failure modes and the design response

| Symptom | Boundary to inspect | Safer response |
|---|---|---|
| UI stops responding during a service call | synchronous IPC on main thread; service queue; lock wait | move work off the UI thread, bound the work, and measure both sides of the call |
| `TransactionTooLargeException` | request/reply object graph and concurrent in-flight transactions | send a small identifier or URI; stream or share bulk data through the intended API |
| `DeadObjectException` or `RemoteException` | remote process died, transaction failed, or reply became unavailable | clear the proxy; reconnect; treat mutating outcome as potentially ambiguous |
| Deadlock around two services | nested synchronous calls and locks held across the boundary | release locks before IPC; avoid callback cycles; redesign the ownership boundary |
| `SecurityException` | UID, permission, export, service policy, or invalid caller context | authenticate at the service method boundary; do not trust caller-supplied IDs |
| One-way call appears to disappear | service may be frozen/dead or local path may still be synchronous | use one-way only for fire-and-forget semantics; add acknowledgement/status if needed |

The engineering pattern is to treat the Binder interface as a small API. Specify whether methods are synchronous, whether calls may be concurrent, which identity is authorized, how payload size is bounded, and what retry means. Error handling is part of that contract, not a caller-side afterthought.

## A practical investigation path

Suppose tapping a button sometimes produces no result. First identify the actual client and service processes. Confirm that the service was bound and that the `IBinder` is a proxy rather than a local interface. Next record which method was called, which executor/thread issued it, whether it is synchronous or `oneway`, and how the app handles reply/errors. Only then inspect deeper transport details.

On a test device you own, `adb shell service list` shows names registered in the accessible ServiceManager context, while `adb shell dumpsys <service>` asks a dump-capable system service for diagnostic state. `adb shell dumpsys activity services` can show framework-managed service state. Availability and permission vary by build; these commands do not enumerate arbitrary app-bound Binder references. A system trace in Android Studio/Perfetto can help correlate client blocking, Binder transactions, target threads and scheduling. Capture only what the test requires and avoid collecting other users’ data. Android’s ANR and tracing guides explain the supported diagnostic workflow.

Do not treat `/sys/kernel/debug/binder`, `/dev/binder`, private Binder transaction logs, or a fixed `dumpsys` layout as a public app interface. Paths and access depend on kernel, build, root and SELinux policy. An absent debug file on a retail device is not evidence that Binder was unused. No device trace or runtime experiment was performed for this chapter.

## Check your understanding

1. How can the same AIDL interface be local in one test and remote in production? Which thread and caller-identity assumptions change?
2. Why is a synchronous AIDL method with a `void` return still blocking? What does `oneway` change, and what does it not promise?
3. A service commits an operation, dies before returning the reply, and the client sees `RemoteException`. Why may blind retry duplicate work? Name two ways to make the outcome recoverable.
4. Why can a safe app-level service not be reduced to “the Binder object is a capability token”? Identify at least three authorization layers or checks.
5. Two services call each other while holding their own locks. Draw the wait-for cycle and propose an interface or lock-scope change.
6. Several modest calls trigger a transaction-size failure. Explain the shared in-flight buffer and propose a control/data split.

A good answer points to a boundary, the evidence that would support a hypothesis, and the API contract that limits what the system guarantees.

## Connections

- [[android-architecture]] — framework, system service, Binder, HAL and kernel responsibilities.
- [[android-kernel-extensions]] — Binder driver, transaction buffers, DMA-BUF, SELinux and process isolation.
- [[android-system-services]] — service publication, service lookup and framework managers.
- [[android-activitythread-internals]] and [[android-handler-looper]] — callbacks, message loops and app-process execution.
- [[android-service-internals]] and [[android-app-components]] — bound-service lifetime, export rules and client cleanup.
- [[android-app-startup-performance]] and [[android-process-memory]] — startup paths, process reclaim and state restoration.
- [[os-processes-threads]] — address spaces, concurrency and process lifetime.

## Primary references

- [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview)
- [Binder threading model](https://source.android.com/docs/core/architecture/ipc/binder-threading)
- [Android AIDL guide](https://developer.android.com/develop/background-work/services/aidl)
- [AIDL language](https://source.android.com/docs/core/architecture/aidl/aidl-language)
- [AIDL backends](https://source.android.com/docs/core/architecture/aidl/aidl-backends)
- [Stable AIDL](https://source.android.com/docs/core/architecture/aidl/stable-aidl)
- [AIDL for HALs](https://source.android.com/docs/core/architecture/aidl/aidl-hals)
- [Bound services](https://developer.android.com/develop/background-work/services/bound-services)
- [Binder API](https://developer.android.com/reference/android/os/Binder)
- [IBinder reference](https://developer.android.com/reference/android/os/IBinder)
- [Parcel reference](https://developer.android.com/reference/android/os/Parcel)
- [TransactionTooLargeException](https://developer.android.com/reference/android/os/TransactionTooLargeException)
- [ParcelFileDescriptor](https://developer.android.com/reference/android/os/ParcelFileDescriptor)
- [Android app sandbox](https://source.android.com/docs/security/app-sandbox)
- [Diagnose ANRs](https://developer.android.com/topic/performance/vitals/anr)
- [System tracing](https://developer.android.com/topic/performance/tracing)
- [AOSP Binder driver source](https://android.googlesource.com/kernel/common/+/refs/heads/android-mainline/drivers/android/binder.c)
- [AOSP Binder UAPI](https://android.googlesource.com/kernel/common/+/refs/heads/android-mainline/include/uapi/linux/android/binder.h)
- [AOSP Java Binder source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/os/Binder.java)
- [AOSP Java Parcel source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/os/Parcel.java)
- [AOSP native Binder process state](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/libs/binder/ProcessState.cpp)
- [AOSP ServiceManager implementation](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/cmds/servicemanager/ServiceManager.cpp)
