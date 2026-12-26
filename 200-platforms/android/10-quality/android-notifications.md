---
title: "Android notifications: channels, permission, delivery, and interaction"
created: 2026-01-27
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
tags:
  - topic/android
  - topic/notifications
  - type/deep-dive
  - level/advanced
related:
  - "[[android-overview]]"
  - "[[android-service-internals]]"
  - "[[android-intent-internals]]"
  - "[[android-permissions-security]]"
  - "[[android-broadcast-internals]]"
  - "[[android-background-work]]"
  - "[[android-compose]]"
cs-foundations: [publish-subscribe, observer-pattern, ipc, capability-security, state-management]
prerequisites:
  - "[[android-app-components]]"
  - "[[android-activity-lifecycle]]"
  - "[[android-permissions-security]]"
  - "[[android-intent-internals]]"
  - "[[android-background-work]]"
---

# Android notifications: channels, permission, delivery, and interaction

## Why notifications are harder than posting a card

An app can construct a `Notification` and submit it to `NotificationManager`. That does not mean the person will see a banner, hear a sound, find it in the drawer, or even receive it at the moment the app expects. The platform, the app's notification permission, the channel's user-controlled settings, device policy, ranking, grouping, and current system UI all affect the result. The user remains in control and may silence, hide, group, defer, or dismiss what the app requested.

This distinction matters in product design. A delivery app should keep the authoritative delivery state on its service and show a notification as a useful prompt to open the app. It must not treat a notification callback or a successful `notify()` call as proof that the customer received the update. A notification is an interruption and interaction surface, not a durable message queue, receipt, or substitute for synchronized application state.

This chapter follows a notification from application code to the system interface, then examines the permission, channel, action, background-work, and testing decisions that change its behavior. It covers public Android and AndroidX APIs. It does not promise identical visuals across Android releases or manufacturers; use an emulator and representative devices to validate the user experience you actually ship.

```mermaid
flowchart LR
    A[App builds notification] --> B[NotificationManager request]
    B --> C[Platform checks package, permission, and channel]
    C --> D[System evaluates settings and presentation]
    D --> E[System UI may alert, show quietly, group, or hide]
    E --> F[Person may open, act, dismiss, or ignore]
    F --> G[App reloads authoritative state]
```

The diagram is a learning model, not a promise about the operating system's internal call sequence. Android's `NotificationManagerService` and `NotificationRecord` are useful implementation references, but their internal data structures and policy change. App developers should depend on the SDK contract, not on an assumed database, queue, ranking formula, or fixed per-second delivery quota. A source-level observation about one platform revision cannot establish behavior for every release and vendor build.

## Start with a user-visible purpose

Before choosing an API, answer three questions:

1. **What changed?** Name the real event, such as “Courier is 5 minutes away.” Avoid a notification for a background synchronization that has no immediate value.
2. **Why interrupt now?** If the person can safely learn about it later, prefer an in-app update or a quiet notification. Urgency is a user-experience decision, not a priority constant that guarantees interruption.
3. **What happens when tapped?** Open the relevant screen, restore its context, and load current state. If the event is no longer current, explain that clearly rather than replaying stale content.

A sound or banner is never guaranteed. Focus on a useful title and concise content that still make sense in the notification drawer and on a locked screen. Use the platform's standard templates for common experiences: `BigTextStyle` for longer text, `BigPictureStyle` for an image, `MessagingStyle` for a conversation, `MediaStyle` for media controls, and `CallStyle` for an eligible call. A custom `RemoteViews` layout gives more control but also more ways to become cramped, inaccessible, or visually inconsistent. Android 12 changed the presentation of custom notifications; test the collapsed, expanded, and heads-up forms on the OS versions you support. Prefer a standard template unless the custom layout materially improves the task.

## Channels define user-controlled categories

On Android 8.0 (API 26) and later, an app targeting API 26 or later must post notifications to a channel ([channel guide](https://developer.android.com/develop/ui/compose/notifications/channels)). A channel is a stable, user-visible category such as “Order updates” or “Direct messages.” It is not an individual event and should not be created with a new ID for every message.

Create channels before posting to them. Channel creation is idempotent: create the same ID on startup or before use and Android retains the user's choices. Give each channel a clear name and description, and avoid categories that differ only to bypass a person's decision to silence the app. Once a channel has been registered, the app cannot programmatically change its importance or other user-controlled behavior. The user can change those settings in system settings; inspect the channel state when it matters and provide a settings link where appropriate. Deleting and recreating a channel to undo the user's choice is not a legitimate migration strategy.

| Requested importance | Intended category | What the app must not promise |
|---|---|---|
| `IMPORTANCE_HIGH` | Time-sensitive, potentially interruptive events | A heads-up banner, sound, or immediate interruption on every device |
| `IMPORTANCE_DEFAULT` | Important events that need ordinary drawer presence | A particular sound or visual treatment |
| `IMPORTANCE_LOW` | Useful, non-urgent updates | A banner or audible alert |
| `IMPORTANCE_MIN` | Very quiet information, where supported | Prominent placement or attention |
| `IMPORTANCE_NONE` / blocked channel | The user has disabled the channel | That the app can restore delivery by changing channel settings |

Importance is an input to system presentation, not an entitlement to attention. Likewise, notification priority on older Android releases is not a cross-version guarantee. Use the least interruptive category that still serves the person.

```java
// Call once during application initialization; this is safe to repeat.
private static final String CHANNEL_ORDER_UPDATES = "order_updates";

static void ensureOrderUpdatesChannel(Context context) {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;

    NotificationManager manager = context.getSystemService(NotificationManager.class);
    if (manager == null) return;

    NotificationChannel channel = new NotificationChannel(
        CHANNEL_ORDER_UPDATES,
        "Order updates",
        NotificationManager.IMPORTANCE_DEFAULT
    );
    channel.setDescription("Changes to deliveries you are tracking");
    manager.createNotificationChannel(channel);
}
```

Keep channel IDs stable across releases. If the product's categories really change, design a migration that explains the new choice; do not silently clone channels to regain an importance level the user already lowered. On pre-26 devices, channel APIs do not exist, so use the compatible notification API and test the older behavior separately.

## Permission is a separate gate

For apps targeting Android 13 (API 33) or later, `POST_NOTIFICATIONS` is a runtime permission for ordinary notifications ([permission guide](https://developer.android.com/develop/ui/compose/notifications/notification-permission)). Declare it in the manifest and request it in context, after explaining the benefit of the specific feature. Handle denial without a loop or a dead end: the core task should remain usable, and the app can show current information in its own interface.

The prompt timing and upgrade experience depend on target SDK, installation history, OS version, and prior user choices. On Android 13 and later, a denial is not evidence that an app may keep prompting until it wins. A person can later change the permission in Settings. Check current permission when posting or when the feature needs it, and distinguish app-level permission from channel-level blocking.

A denial does not generally prevent an app from starting a foreground service. The service still must provide its required notification, while Android 13+ can omit that notification from the normal notification drawer and expose the running app in the system's active-apps or Task Manager surface. That is not a workaround for permission: the foreground work remains subject to service rules, and the person should still understand that it is running. Media-session notifications and qualifying self-managed call apps have specific exemptions; do not generalize those exceptions to ordinary app notifications.

```java
static boolean canPostNotifications(Context context) {
    return Build.VERSION.SDK_INT < 33 ||
        ContextCompat.checkSelfPermission(
            context, Manifest.permission.POST_NOTIFICATIONS
        ) == PackageManager.PERMISSION_GRANTED;
}
```

Request the permission through the Activity Result API from the user action that makes the need clear. Avoid requesting it during an unrelated launch screen. If the answer is “no,” keep a useful in-app path and offer Settings only when the person asks to enable notifications or reaches a feature that depends on them.

## A notification action is delegated authority

A `PendingIntent` is a capability: it lets another process perform an operation later using the creator's identity. Treat it as a security-sensitive object. Prefer an explicit destination, scope the operation to the task, and use `FLAG_IMMUTABLE` unless the system or a recipient must add data. Apps targeting Android 12 (API 31) or later must declare whether a pending intent is mutable or immutable ([security guidance](https://developer.android.com/privacy-and-security/risks/pending-intent)). Inline reply with `RemoteInput` is one case that requires mutability; ordinary content and action intents generally do not.

PendingIntent identity is not determined by extras alone. If an app creates multiple operations with the same underlying identity, a later request can retrieve or update an earlier one. Choose request codes and intent identity deliberately, use `FLAG_UPDATE_CURRENT` when updating the extras for the same logical operation, and avoid putting secrets in the intent. When an action arrives, validate that the referenced record still exists and that the current user is authorized to change it. Make operations idempotent when duplicate taps, retries, or stale notifications could otherwise cause duplicate work.

```java
static PendingIntent orderDetailsIntent(Context context, String orderId) {
    Intent intent = new Intent(context, OrderDetailsActivity.class)
        .setAction("com.example.orders.OPEN_ORDER")
        .setData(Uri.parse("app://orders/" + Uri.encode(orderId)));

    int flags = PendingIntent.FLAG_UPDATE_CURRENT;
    if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;

    return PendingIntent.getActivity(
        context, orderId.hashCode(), intent, flags
    );
}
```

The example makes the destination explicit, differentiates records with intent data and request code, and marks the operation immutable on releases that support the flag. A hash collision is possible, so production code should use a stable unique identifier or a collision-safe request-code strategy for the domain. Do not place a user token in the URI; reload the record through the app's authenticated data layer.

A direct-reply action is deliberately different: the system must attach the reply text, so the receiver's pending intent must be mutable. Keep it explicit and validate the reply as untrusted input. In the example, `context`, `conversationId`, and `notificationId` belong to the notification being built. Use a stable notification ID for that logical item and include enough operation identity in the data URI so a stale notification cannot be confused with a different action.

```java
RemoteInput remoteInput = new RemoteInput.Builder("reply_text")
    .setLabel("Reply")
    .build();

Intent replyIntent = new Intent(context, ReplyReceiver.class)
    .setAction("com.example.messages.REPLY")
    .setData(Uri.parse("app://messages/" + Uri.encode(conversationId)
        + "/reply/" + notificationId));

int replyFlags = PendingIntent.FLAG_UPDATE_CURRENT;
if (Build.VERSION.SDK_INT >= 31) {
    replyFlags |= PendingIntent.FLAG_MUTABLE;
} else if (Build.VERSION.SDK_INT >= 23) {
    replyFlags |= PendingIntent.FLAG_IMMUTABLE;
}

PendingIntent replyPendingIntent = PendingIntent.getBroadcast(
    context, notificationId, replyIntent, replyFlags
);

NotificationCompat.Action replyAction = new NotificationCompat.Action.Builder(
    R.drawable.ic_reply,
    "Reply",
    replyPendingIntent
).addRemoteInput(remoteInput).build();
```

This snippet illustrates the mutability choice; a production receiver should also extract the `RemoteInput` result, validate length and content, confirm the signed-in account and conversation, submit through the app's normal service, and update the conversation from authoritative state. Do not trust a notification action merely because Android delivered it.

A receiver should keep its main-thread work short. `goAsync()` gives it a bounded opportunity to hand off work, not an unlimited background lifetime. The domain calls below represent app-specific repositories and must validate account membership and message policy. The stable action ID in the URI is useful for server-side idempotency when the same reply action is retried.

```java
public final class ReplyReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        Bundle results = RemoteInput.getResultsFromIntent(intent);
        CharSequence raw = results == null ? null : results.getCharSequence("reply_text");
        String reply = raw == null ? "" : raw.toString().trim();
        Uri data = intent.getData();
        if (data == null || reply.isEmpty() || reply.length() > 2000) return;

        java.util.List<String> path = data.getPathSegments();
        if (path.size() != 3 || !"reply".equals(path.get(1))) return;
        String conversationId = path.get(0);
        String actionId = path.get(2);
        PendingResult pending = goAsync();
        Context appContext = context.getApplicationContext();

        ReplyWork.executor().execute(() -> {
            try {
                Session session = AppGraph.sessions(appContext).currentSession();
                if (session != null) {
                    AppGraph.messages(appContext).sendReply(
                        session, conversationId, reply, actionId
                    );
                }
            } catch (RuntimeException error) {
                AppGraph.errors(appContext).record(error);
            } finally {
                pending.finish();
            }
        });
    }
}
```

The receiver limits the reply length and checks the action URI shape before it passes data to the app layer. The server or repository still must authorize the current session, reject a conversation the user cannot access, and deduplicate by the stable action ID. `goAsync()` must finish promptly; for work that can outlive a receiver's short processing window, enqueue supported persistent work instead.

For apps targeting Android 12+, a notification tap should not launch an intermediate receiver or service whose only job is to call `startActivity()` ([trampoline behavior](https://developer.android.com/about/versions/12/behavior-changes-12#notification-trampolines)). Android blocks this notification trampoline pattern. Put the intended Activity in the content `PendingIntent` so the user action has a direct destination. This rule is narrower than “notification actions cannot start an Activity”: direct user interaction with an explicit Activity pending intent is the normal navigation path.

## Build the notification from current state

Use a stable integer ID to update the same logical notification as progress changes. Keep the content useful even when the system renders only a compact form. On the lock screen, choose a visibility level consistent with the sensitivity of the content; do not put private message text or account details in public metadata. A tap should navigate to the right destination, then fetch current state rather than trusting old text embedded in the notification.

```java
static void showOrderUpdate(Context context, String orderId, String summary) {
    if (!canPostNotifications(context)) return;

    PendingIntent openOrder = orderDetailsIntent(context, orderId);
    Notification notification = new NotificationCompat.Builder(
        context, CHANNEL_ORDER_UPDATES
    )
        .setSmallIcon(R.drawable.ic_delivery)
        .setContentTitle("Delivery update")
        .setContentText(summary)
        .setContentIntent(openOrder)
        .setAutoCancel(true)
        .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
        .setCategory(NotificationCompat.CATEGORY_STATUS)
        .build();

    NotificationManagerCompat.from(context)
        .notify(orderId.hashCode(), notification);
}
```

This example intentionally omits app-specific icon setup, localization, grouping, and error reporting. `notify()` means that the app submitted an update; it does not prove presentation. If notifications are disabled, keep the delivery state available in the app and synchronize it independently.

For evolving tasks, use progress APIs rather than repeatedly inventing new notification IDs. `NotificationCompat.Builder.setProgress()` supports familiar determinate and indeterminate progress presentations. On Android 16 (API 36), the platform's `Notification.ProgressStyle` represents user-initiated journeys with progress segments and milestones. Guard API-36-only code and retain a comprehensible fallback for older devices. A progress notification is not a keepalive mechanism; when the work must be visible and user-perceptible, the foreground-service requirements still apply.

## Foreground work is not a notification trick

A foreground service is for work that is noticeable to the user and must continue while the app is not in the foreground, such as navigation or an active call. It is not a general way to keep a process alive, bypass background limits, or make every notification reliable. Declare the correct foreground-service type and its required permissions, show the service notification promptly, and stop the service once the user-visible work is complete.

Starting with Android 14 (API 34), apps targeting that release must declare appropriate foreground-service types and their type-specific permissions for the services they start ([type requirements](https://developer.android.com/about/versions/14/changes/fgs-types-required)). Later Android releases add restrictions for particular types and start contexts. For example, Android 15's six-hour-per-24-hour limit applies to the `mediaProcessing` foreground-service type under its documented conditions ([timeout details](https://developer.android.com/about/versions/15/behavior-changes-all#fgs-timeout)); it is not a universal six-hour limit for all foreground services. Android 15 also restricts starting `dataSync` and `mediaPlayback` foreground services from `BOOT_COMPLETED` receivers for apps targeting API 35 or later ([boot-completed restrictions](https://developer.android.com/about/versions/15/behavior-changes-all#boot-completed-fgs)). Check the current versioned requirements before adding a type or boot path; a type name does not grant an exemption from background-start rules.

Use WorkManager for deferrable, persistent work that should run under constraints, such as uploading queued content. A worker may be delayed by battery, network, quota, or system policy; it is not a precise alarm. If a user explicitly starts a long-running task that truly must remain visible, select the supported foreground-work pattern for the OS and library versions you target. An ongoing notification should explain the activity and provide a meaningful way to stop or return to it.

## Conversation, grouping, and bubbles

For a messaging experience, use `MessagingStyle` with sender and message metadata so system UI can present a conversation appropriately. Associate the notification with a conversation shortcut where the platform supports it, and use a stable person/conversation identity. Group several notifications from the same workflow to reduce clutter; give the group summary a useful aggregate description. Grouping does not make the messages durable and does not authorize access to message contents.

`BubbleMetadata` is a separate conversation-oriented feature. The app may request a bubble for an eligible conversation, but the person and system decide whether it appears and how it is presented. Android 17 documentation also describes broader system bubble/windowing behavior that lets a user add apps to a bubble-like windowing mode. Do not confuse that system-level user choice with an app's `Notification.BubbleMetadata`, and do not rely on bubbles for ordinary navigation. Verify the feature against the actual Android version and form factor; API availability does not guarantee that users will enable it.

For calls, prefer `CallStyle` and the platform's supported call integration. Full-screen intents are tightly scoped. For apps targeting Android 14 (API 34) or later, the platform limits full-screen-intent access to qualifying calling and alarm use cases; Google Play also applies eligibility rules. Check `NotificationManager.canUseFullScreenIntent()` where applicable, explain the purpose clearly, and provide a normal high-priority notification fallback if access is unavailable. A full-screen intent is not a generic way to force an Activity over whatever the person is doing.

Do Not Disturb and interruption filters belong to the person and the system. An app can inspect policy under the documented access rules, but it should not treat DND as an obstacle to evade. Similarly, `NotificationListenerService` exposes sensitive notification access and requires an explicit user grant through system settings. It is appropriate for a user-facing listener feature, not as a shortcut for monitoring an app's own notifications or building an invisible analytics feed.

## Delivery paths converge on application state

A local notification and a push-triggered notification are different routes into the same user experience. Neither route makes notification presentation a source of truth. Keep state in the app's service or durable store, and reconcile when the user opens the screen.

```mermaid
flowchart LR
    S[Service owns current state] --> P[FCM sends a change hint]
    P --> Q{App state and payload type}
    Q -->|background notification payload| U[System may show tray entry]
    Q -->|foreground or data payload| A[App handles a short callback]
    L[Local app event] --> N[App posts through NotificationManager]
    U --> X[Person opens app]
    A --> X
    N --> X
    X --> R[Reload and reconcile current state]
    R --> S
```

## Push delivery is not the same as local notification posting

Firebase Cloud Messaging (FCM) can deliver notification and data payloads, but the callback path depends on app state and payload type. When the app is in the background, a notification message can be placed directly in the system tray; the app's message callback is not invoked at that time ([FCM Android receive guide](https://firebase.google.com/docs/cloud-messaging/android/receive-messages)). In the foreground, the app receives the message and decides how to present it. Data messages are handled by app code subject to background execution limits. Therefore, code that updates UI only inside `onMessageReceived()` will miss some background notification-payload behavior.

Keep the server's event or entity as the source of truth. Treat a push as a signal that state may have changed, not as a guaranteed, ordered, exactly-once event log. Handle duplicate or delayed delivery, refresh from the service when the app opens, and keep the callback short. If additional processing is necessary, enqueue appropriate work rather than performing a long network operation in a short-lived message callback. High-priority delivery is intended for time-sensitive, user-visible outcomes; repeatedly using it for invisible work can affect delivery treatment. FCM delivery does not override notification permission, channel settings, device connectivity, or user choice.

## Exact alarms are not a notification reliability switch

Most reminders do not need exact timing. Use an inexact alarm or WorkManager when a delay is acceptable, and let the person see the reminder when the app next runs if delivery conditions prevent prompt work. Exact alarms are for user-facing features whose core function requires precise time, such as a qualifying alarm clock or calendar event. They have special permission and power implications and should not be used to bypass background execution limits.

For apps targeting Android 14 (API 34) or later, `SCHEDULE_EXACT_ALARM` is denied by default for many new installs ([exact-alarm changes](https://developer.android.com/about/versions/14/changes/schedule-exact-alarms)). Certain qualifying use cases may use `USE_EXACT_ALARM` under platform and distribution policy. Check permission and exact-alarm access at the time you schedule, handle revocation, and provide an appropriate fallback. Even an exact alarm does not guarantee that a notification will make sound or appear prominently: permission, channel, DND, and system UI rules still apply.

## Android 16 progress-style example

`Notification.ProgressStyle` is a platform API added in API 36 for progress-centric notifications, including user-initiated journeys with segments and milestones ([feature guide](https://developer.android.com/about/versions/16/features/progress-centric-notifications), [API reference](https://developer.android.com/reference/android/app/Notification.ProgressStyle)). The following Java example uses the API only on Android 16 or later. The milestone labels and progress must be updated from real task state; do not animate invented progress to keep a person waiting.

```java
if (Build.VERSION.SDK_INT >= 36) {
    Notification.ProgressStyle style = new Notification.ProgressStyle()
        .setProgress(42)
        .setProgressSegments(Arrays.asList(
            new Notification.ProgressStyle.Segment(25),
            new Notification.ProgressStyle.Segment(35),
            new Notification.ProgressStyle.Segment(40)
        ))
        .setProgressTrackerIcon(
            Icon.createWithResource(context, R.drawable.ic_delivery)
        );

    Notification notification = new Notification.Builder(
        context, CHANNEL_ORDER_UPDATES
    )
        .setSmallIcon(R.drawable.ic_delivery)
        .setContentTitle("Delivery in progress")
        .setContentText("Courier is on the way")
        .setStyle(style)
        .build();

    context.getSystemService(NotificationManager.class)
        .notify(orderId.hashCode(), notification);
}
```

The API includes additional segment, milestone, and tracker configuration. Confirm constructor and method availability against the compile SDK you use; retain a standard notification or `setProgress()` fallback on earlier releases. Do not post the same notification twice with conflicting progress from multiple sources; make one state owner responsible for updates.

## Test the behavior, not a particular screenshot

The notification experience varies with OS version, channel state, permission history, device configuration, and manufacturer changes. A useful test plan checks the result and the fallback, not only whether a card exists in the drawer.

| Dimension | Cases to exercise | Expected product behavior |
|---|---|---|
| Platform | API 25, 26, 32, 33, 34, 35, 36, and the latest supported preview/device | Correct legacy/channel APIs and version-gated behavior |
| Permission | Granted, denied, later enabled in Settings, upgrade/pre-grant path where applicable | Clear in-app state; no repeated prompt loop; re-check current access |
| Channel | Default, lowered importance, blocked, changed by the user | Respect the user's choice and expose useful channel settings |
| Presentation | Drawer, collapsed, expanded, lock screen, grouped, quiet mode | Content remains understandable without relying on a banner |
| Interaction | Content tap, each action, stale ID, duplicate tap, signed-out user | Correct destination; validate and safely handle stale or repeated actions |
| Background | Foreground/background FCM payload, offline device, process recreation | Refresh authoritative state; do not assume immediate or exactly-once delivery |
| Special work | Foreground-service start, stop action, exact-alarm access revoked | Correct type/permission; visible stop path; fallback scheduling |
| Privacy | Public and private lock-screen settings, reply content | No sensitive text is exposed in public context |

Use tests with permission and channel state reset deliberately; a developer's long-used emulator may have stored choices that conceal first-install behavior. Inspect runtime logs and the app's own state, but never infer that a successful API call proves that System UI alerted the person.

### Misconceptions to remove

- **“There is a fixed public limit such as 50 notifications per second.”** The SDK contract does not promise such a universal delivery quota. Do not build a product guarantee around an asserted internal token bucket or rate. Coalesce redundant updates because it is better for people, not because an undocumented number is a contract.
- **“`notify()` means the notification was delivered.”** It means the app submitted a notification update. Permission, channel state, system policy, and later user actions determine what happens next.
- **“A foreground service keeps my process alive indefinitely.”** It does not. The work must meet foreground-service rules, use an appropriate type, and stop when the visible task ends.
- **“A high-importance channel forces a heads-up alert.”** The platform and the person control presentation. Importance communicates the app's requested category.
- **“Exact alarms make notifications reliable.”** They affect scheduling precision under the permission and policy rules; they do not bypass notification permission or presentation settings.
- **“Every push runs `onMessageReceived()`.”** Background notification payloads may be displayed by the system without that callback.
- **“A notification can open a full-screen Activity whenever the app asks.”** Full-screen access is restricted to qualifying use cases and remains subject to system and distribution policy.

The engineering consequence is simple: keep product state durable in the app's backend or database, send concise notification prompts, and recover the correct state when the user returns. A notification is a convenient edge of a workflow, not the workflow itself.

## Connections to other Android topics

- [[android-permissions-security]] explains runtime permission timing, user choice, and capability checks. Treat `POST_NOTIFICATIONS` and exact-alarm access as separate gates.
- [[android-background-work]] compares WorkManager, alarms, jobs, and foreground services. Select the mechanism from the work's timing and user-visible requirements, not from the wish to force a notification.
- [[android-app-components]] and [[android-intent-internals]] explain explicit component destinations and how a `PendingIntent` delegates an operation.
- [[android-broadcast-internals]] helps reason about broadcast receivers such as a narrowly scoped reply receiver.
- [[android-compose]] provides UI patterns for the in-app fallback when notification permission is denied.
- [[ios-notifications]] offers a useful comparison with APNs and iOS authorization; do not assume Android channel semantics transfer to iOS.

## Check your understanding

1. What does a successful call to `NotificationManager.notify()` prove, and what does it not prove?
2. Why should the channel ID remain stable after a person changes its settings?
3. Which property of a reply action requires a mutable `PendingIntent`, and what input validation still belongs in the receiver?
4. How should a delivery app behave when permission is denied or a background FCM message is delayed?
5. Why does `SCHEDULE_EXACT_ALARM` not imply a sound or heads-up notification?
6. Which claims in a notification design should be verified against the SDK contract, which against versioned platform documentation, and which on actual devices?

A good answer distinguishes **request**, **scheduling or transport**, **presentation**, and **user observation**. They are related stages, but they are not interchangeable guarantees.

## Primary references

The following public documentation was reviewed on 2026-11-06. Versioned behavior can change, so check the page for the Android release and target SDK you support.

- [Notifications overview](https://developer.android.com/develop/ui/views/notifications)
- [Create and update notifications](https://developer.android.com/develop/ui/compose/notifications/create-notification)
- [Notification channels](https://developer.android.com/develop/ui/compose/notifications/channels)
- [Notification runtime permission](https://developer.android.com/develop/ui/compose/notifications/notification-permission)
- [Notification API reference](https://developer.android.com/reference/android/app/Notification)
- [NotificationChannel API reference](https://developer.android.com/reference/android/app/NotificationChannel)
- [NotificationManager API reference](https://developer.android.com/reference/android/app/NotificationManager)
- [Android 12 notification trampoline behavior](https://developer.android.com/about/versions/12/behavior-changes-12#notification-trampolines)
- [PendingIntent security guidance](https://developer.android.com/privacy-and-security/risks/pending-intent)
- [Foreground services](https://developer.android.com/develop/background-work/services/fgs)
- [Foreground-service types](https://developer.android.com/develop/background-work/services/fgs/service-types)
- [Android 14 foreground-service type requirement](https://developer.android.com/about/versions/14/changes/fgs-types-required)
- [Android 15 foreground-service changes](https://developer.android.com/about/versions/15/changes/foreground-service-types)
- [Android 15 foreground-service behavior changes](https://developer.android.com/about/versions/15/behavior-changes-all#fgs-timeout)
- [Android 15 boot-completed restrictions](https://developer.android.com/about/versions/15/behavior-changes-all#boot-completed-fgs)
- [Android 16 progress-centric notifications](https://developer.android.com/about/versions/16/features/progress-centric-notifications)
- [Notification.ProgressStyle API reference](https://developer.android.com/reference/android/app/Notification.ProgressStyle)
- [Full-screen intent restrictions](https://developer.android.com/about/versions/14/behavior-changes-14#secure-full-screen-intent-notifications)
- [Notification.MessagingStyle API reference](https://developer.android.com/reference/android/app/Notification.MessagingStyle)
- [Notification.CallStyle API reference](https://developer.android.com/reference/android/app/Notification.CallStyle)
- [Notification bubbles](https://developer.android.com/develop/ui/compose/notifications/bubbles)
- [Notification grouping](https://developer.android.com/develop/ui/views/notifications/group)
- [NotificationListenerService API reference](https://developer.android.com/reference/android/service/notification/NotificationListenerService)
- [Alarm scheduling guidance](https://developer.android.com/develop/background-work/services/alarms)
- [Android 14 exact-alarm permission changes](https://developer.android.com/about/versions/14/changes/schedule-exact-alarms)
- [FCM messages on Android](https://firebase.google.com/docs/cloud-messaging/android/receive-messages)
- [AndroidX NotificationCompat API reference](https://developer.android.com/reference/androidx/core/app/NotificationCompat)
- [AOSP NotificationManagerService source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/notification/NotificationManagerService.java?format=TEXT) and [NotificationRecord source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/notification/NotificationRecord.java?format=TEXT). These are mutable implementation snapshots, not application API guarantees.

## Next steps

| Direction | Read | Why |
|---|---|---|
| Permission model | [[android-permissions-security]] | Runtime permissions and platform capabilities |
| Background execution | [[android-background-work]] | WorkManager, alarms, and foreground services |
| Components | [[android-app-components]] | Activities, receivers, and explicit destinations |
| Platform overview | [[android-overview]] | Return to the Android learning map |
| Cross-platform comparison | [[ios-notifications]] | Compare Android channels with APNs authorization |
