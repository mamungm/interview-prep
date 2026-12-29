---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---

# Java Concurrency

## Concurrency Basics

**Big idea:** threads are powerful and hard to avoid in Java, but they make correct programs harder to write.

### How we got here

| Stage | What runs | Limitation or gain |
|---|---|---|
| No operating system | One program with the whole machine | Wastes expensive hardware |
| Processes | Many isolated programs | Communication between them is coarse and costly |
| Threads | Many flows of control inside one process | Easy data sharing, but also easy data corruption |

Processes and threads exist for the same three reasons:

- **Resource use:** do other work while something waits for I/O.
- **Fairness:** share the machine among users and programs.
- **Convenience:** several focused tasks are simpler than one program doing everything.

Threads **share** memory (the heap) and file handles. Each thread has its **own** program counter, stack and local variables.

### Benefits of threads

- **Use multiple processors.** A single-threaded program runs on only one CPU at a time. Threads also help on one CPU, because one can work while another waits for I/O.
- **Simpler design.** Give each task its own thread and write it as straight-line code. Servlets and RMI work this way.
- **Easier asynchronous handling.** With one thread per client, a blocking read stalls only that client.
- **Responsive UIs.** Run long work outside the event thread so the screen doesn't freeze.

### Risks of threads

| Risk | Meaning | Examples |
|---|---|---|
| **Safety** | Something bad happens | Race condition, wrong results |
| **Liveness** | Something good never happens | Deadlock, starvation, livelock |
| **Performance** | Good things happen too slowly | Context switching, synchronization cost |

### Race condition example

```java
class Counter {
    private int count = 0;

    int next() {
        return count++;   // NOT atomic: read, add 1, write
    }
}
```

Two threads can interleave like this:

```
count = 5
Thread A: reads 5
Thread B: reads 5
Thread A: writes 6, returns 5
Thread B: writes 6, returns 5   <-- duplicate value, one update lost
```

**Fix:** allow only one thread in the method at a time.

```java
synchronized int next() {
    return count++;
}
```

Without synchronization there is a second problem, **visibility**: one thread's change may not be seen by other threads, because the compiler and CPU may cache or reorder operations.

### Threads are everywhere

You may be writing multithreaded code without ever creating a thread.

| Source | What to watch |
|---|---|
| JVM | Runs its own housekeeping threads, such as garbage collection, plus `main` |
| `Timer` | Runs tasks on its own thread |
| Servlets and JSPs | One servlet can handle many requests at once, so it must be thread-safe |
| RMI | A remote object can be called by several threads at once |
| Swing and AWT | Components are not thread-safe, so touch them only on the event thread |

**Thread safety is contagious:** if a framework thread reaches your data, every other code path that uses that data must be thread-safe too.

### Remember

1. Shared, changeable data is the source of the trouble.
2. `x++` looks like one step but is three.
3. Think about safety, liveness and performance.
4. Frameworks create threads for you.

### Check yourself

1. Why can two calls to `Counter.next()` return the same number?
2. What is the difference between a safety failure and a liveness failure?
3. Why must a servlet be thread-safe if you never start a thread?

---

*Note added beyond the book (published 2006): Java 21 introduced virtual threads, which make the one-thread-per-request style far cheaper. The safety rules above still apply to them.*

## Thread Safety

Code is **thread-safe** if it behaves correctly when multiple threads run it, however their execution interleaves: no corrupted data, lost updates or unpredictable results.

**Not thread-safe:**

Two threads, **A** and **B**, increment a shared `value` at nearly the same time.

```java
public class Counter {
    private int count = 0;

    public void increment() { count++; }

    public int getCount() { return count; }
}
```

```mermaid
flowchart LR
    LA["A"] ~~~ A1["count → 9"] --> A2["9 + 1 → 10"] --> A3["count = 10"]
    LB["B"] ~~~ S[" "] --> B1["count → 9"] --> B2["9 + 1 → 10"] --> B3["count = 10"]

    classDef label fill:none,stroke:none,font-weight:bold
    classDef blank fill:none,stroke:none
    class LA,LB label
    class S blank
```

## What happens

1. Thread A reads `count` as 9.
2. Thread B also reads 9, before A has written its result.
3. Both threads add 1 and get 10.
4. Both write 10 back to `count`.

**Expected:** 11
**Actual:** 10, so one update is lost.

## Why

`count++` looks like a single operation, but it is three: **read, modify, write**. Another thread can run between these steps.

**Thread-safe:**

```java
public class SafeCounter {
    private int count = 0;

    public synchronized void increment() { count++; }

    public synchronized int getCount() { return count; }
}
```

**Stateless objects are always thread-safe**, since they have no mutable state to corrupt:

```java
public class StatelessFactorizer implements Servlet {
    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        encodeIntoResponse(resp, factors);
    }
}
```

### Atomicity

An **atomic** operation completes entirely or not at all, and no other thread can see it half-done.

`count++` is **not** atomic: it is three steps (read, add, write), and another thread can slip in between them.

```java
public class UnsafeCountingFactorizer implements Servlet {
    private long count = 0;

    public long getCount() { return count; }

    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        count++;   // not atomic
        encodeIntoResponse(resp, factors);
    }
}
```

### Race Conditions

A race condition exists when correctness depends on the timing or interleaving of threads, i.e. on lucky timing. The most common type is **check-then-act**: a possibly stale observation decides what to do next.

*Example:* two threads read the same value, increment it and write it back, so one update is lost.

#### Race Condition in Lazy Initialization

```java
public class LazyInit {
    private ExpensiveObject instance;

    public ExpensiveObject getInstance() {
        if (instance == null) {
            instance = new ExpensiveObject(); // race condition
        }
        return instance;
    }
}
```

<details>
<summary>Details</summary>

Threads A and B call `getInstance` together. A sees `null` and creates an `ExpensiveObject`. Whether B also sees `null` depends on scheduling and on how long A takes to create the object and set the field. If B does, the two callers may get **different instances**, although `getInstance` should always return the same one.

Race conditions don't always cause failure, since unlucky timing is also required, but the damage can be serious. If `LazyInit` creates an application-wide registry, multiple instances could lose registrations or give activities inconsistent views of the registered objects.

</details>

#### Fix for the Counting Factorizer: `AtomicLong`

`AtomicLong` provides atomic increment and read operations.

```java
import java.util.concurrent.atomic.AtomicLong;

public class SafeCountingFactorizer implements Servlet {
    private final AtomicLong count = new AtomicLong(0);

    public long getCount() { return count.get(); }

    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        count.incrementAndGet();
        encodeIntoResponse(resp, factors);
    }
}
```

## Locking

### Intrinsic Locks (`synchronized`)

A `synchronized` block is Java's built-in way to enforce atomicity. It has two parts:

1. A **reference to an object** that serves as the lock
2. A **block of code** guarded by that lock

```java
synchronized (lock) {
    // Access or modify shared state guarded by lock
}
```

A `synchronized` method is shorthand for a block spanning the whole method, locked on the invoking object (static methods lock on the `Class` object).

<details>
<summary>Details</summary>

- Every Java object can act as a lock, called an **intrinsic** or **monitor lock**.
- The lock is acquired on entering the block and released on exit, whether normally or by exception. Entering a block or method guarded by it is the only way to acquire it.
- It is a **mutex**: only one thread owns it at a time. If A wants a lock held by B, A blocks until B releases it, forever if B never does.
- Blocks guarded by the same lock are therefore atomic with respect to each other: as in transactions, the statements appear to run as one indivisible unit.

</details>

```java
public class SynchronizedFactorizer implements Servlet {
    private BigInteger lastNumber;
    private BigInteger[] lastFactors;

    public synchronized void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        if (i.equals(lastNumber)) {
            encodeIntoResponse(resp, lastFactors);
        } else {
            BigInteger[] factors = factor(i);
            lastNumber = i;
            lastFactors = factors;
            encodeIntoResponse(resp, factors);
        }
    }
}
```

This is thread-safe but **responds very poorly**: only one thread can run `service` at a time, defeating the servlet framework's concurrent request handling. While one large number is being factored, other clients wait and extra CPUs may sit idle. Synchronize only the code that touches shared state (see [Liveness and Performance](#liveness-and-performance)).

### `ReentrantLock`

A mutual exclusion lock (in `java.util.concurrent.locks`) that the same thread can acquire repeatedly without deadlocking itself. Each `lock()` increments a hold count; the lock is released when matching `unlock()` calls bring it to zero.

| Feature                | Description                                                                     |
| ---------------------- | ------------------------------------------------------------------------------- |
| Reentrancy             | Owner can re-acquire (recursion, nested locked methods); see `getHoldCount()`   |
| Explicit locking       | Call `lock()`, and `unlock()` in `finally` so exceptions don't leak the lock    |
| Non-blocking and timed | `tryLock()` and `tryLock(timeout, unit)` avoid waiting indefinitely             |
| Interruptible waiting  | `lockInterruptibly()` lets a blocked thread be interrupted                      |
| Optional fairness      | `new ReentrantLock(true)` favors the longest waiter; default favors throughput  |
| Condition variables    | `newCondition()` gives multiple wait/signal queues per lock                     |

```java
import java.util.concurrent.locks.ReentrantLock;

public class Counter {
    private final ReentrantLock lock = new ReentrantLock();
    private int count = 0;

    public void increment() {
        lock.lock();
        try {
            count++;
        } finally {
            lock.unlock();
        }
    }
}
```

**`synchronized` or `ReentrantLock`?**

- `synchronized`: simple mutual exclusion, with automatic release and concise syntax
- `ReentrantLock`: timeouts, `tryLock()`, interruptible acquisition, fairness or separate `Condition` queues

### Guarding State with Locks

- Every access to a shared mutable variable (**reads as well as writes**) must hold the same lock. The variable is then *guarded by* that lock.
- Guard each such variable with exactly one lock, and make clear to maintainers which one.
- A common convention: encapsulate mutable state in an object and synchronize every access on its intrinsic lock.
- All variables in one invariant must be guarded by the **same** lock.

### Liveness and Performance

`CachedFactorizer` uses two short `synchronized` blocks: one for the check-then-act on the cache, one for updating the cached number and factors. The slow factoring runs outside the lock.

```java
@ThreadSafe
public class CachedFactorizer implements Servlet {
    @GuardedBy("this") private BigInteger lastNumber;
    @GuardedBy("this") private BigInteger[] lastFactors;
    @GuardedBy("this") private long hits;
    @GuardedBy("this") private long cacheHits;

    public synchronized long getHits() { return hits; }

    public synchronized double getCacheHitRatio() {
        return (double) cacheHits / (double) hits;
    }

    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = null;
        synchronized (this) {
            ++hits;
            if (i.equals(lastNumber)) {
                ++cacheHits;
                factors = lastFactors.clone();
            }
        }
        if (factors == null) {
            factors = factor(i);
            synchronized (this) {
                lastNumber = i;
                lastFactors = factors.clone();
            }
        }
        encodeIntoResponse(resp, factors);
    }
}
```

## Sharing Objects

Synchronization is not only about atomicity. It also provides **memory visibility**: ensuring that one thread's changes are actually seen by others.

### Visibility

Without synchronization, other threads may not see a modification. **Safe publication** makes an object visible to other threads with its up-to-date state, using synchronization, `volatile`, or thread-safe library classes.

```java
public class NoVisibility {
    private static boolean ready;
    private static int number;

    private static class ReaderThread extends Thread {
        public void run() {
            while (!ready)
                Thread.yield();
            System.out.println(number);
        }
    }

    public static void main(String[] args) {
        new ReaderThread().start();
        number = 42;
        ready = true;
    }
}
```

This may print 42, but it may also:

- **Loop forever:** the reader never sees `ready` become `true`
- **Print 0:** the reader sees `ready` before `number`, due to **reordering**

Operations need not happen in program order, as long as the thread doing them can't tell, even if other threads can.

**Fix:** always synchronize properly when sharing data across threads.

### Stale Data

Unless every access is synchronized, a thread can read an out-of-date value. Staleness is not all-or-nothing: you may see a new value of one variable and a stale value of another written before it.

```java
@NotThreadSafe
public class MutableInteger {
    private int value;
    public int get() { return value; }
    public void set(int value) { this.value = value; }
}

@ThreadSafe
public class SynchronizedInteger {
    @GuardedBy("this") private int value;
    public synchronized int get() { return value; }
    public synchronized void set(int value) { this.value = value; }
}
```

### Non-atomic 64-bit Operations
Reads and writes are normally atomic, but for non-volatile `long` and `double` the JVM may split them into two 32-bit operations. A thread could read the high half of one value and the low half of another. Shared mutable `long`/`double` variables must be `volatile` or lock-guarded.

### Locking and Visibility

If thread A leaves a `synchronized` block and thread B then enters one guarded by the **same lock**, B sees everything A did in or before its block. Without synchronization there is no such guarantee.

```mermaid
%%{init: {"block": {"padding": 16}, "themeCSS": ".edgeLabel { translate: 0px 32px; background: transparent; } .edgeLabel rect { opacity: 0; } .edgeLabel p, .edgeLabel span { background: transparent !important; }"}}%%
block-beta
    columns 3
    TA["Thread A"] space space
    y["y = 1"] space space
    la["lock M"] space space
    x["x = 1"] n1["&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Everything before&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<br/>the unlock on M..."] TB["Thread B"]
    ua["unlock M"] space lb["lock M"]
    endA[" "] space ix["i = x"]
    space:2 ub["unlock M"]
    space:2 jy["j = y"]
    space:2 endB[" "]

    y --> la
    la --> x
    x --> ua
    ua --> endA
    ua -- "... is visible to everything<br/>after the lock on M" --> lb
    TB --> lb
    lb --> ix
    ix --> ub
    ub --> jy
    jy --> endB

    classDef box fill:#ffffff,stroke:#555555,color:#222222
    classDef shaded fill:#d9d9d9,stroke:#555555,color:#222222
    classDef text fill:none,stroke:none,color:#222222
    class ua,lb box
    class y,la,x,ix,ub,jy shaded
    class TA,TB,n1,endA,endB text
```

### Volatile Variables

A `volatile` variable is not cached where other processors can't see it, so a read returns the most recent write by any thread.

```java
public class VolatileExample {
    private volatile boolean flag = false;

    public void setFlag() { flag = true; }

    public boolean getFlag() { return flag; }
}
```

- **Locking** guarantees visibility **and** atomicity
- **`volatile`** guarantees visibility, but does **not** make compound actions like `count++` atomic
- Don't rely heavily on it: such code is more fragile and harder to understand than locking

Use `volatile` only when **all** of these hold:

1. Writes don't depend on the current value, or only one thread ever writes
2. The variable is not part of an invariant with other state variables
3. Locking isn't needed for any other reason while accessing it

## Immutability

An immutable object's state cannot change after construction. It is **always thread-safe**, with invariants established by the constructor.

An object is immutable if:

1. Its state cannot be modified after construction
2. All its fields are `final`
3. It is properly constructed (`this` does not escape during construction)

`final` fields alone are not enough, because they can reference mutable objects.

### Immutable Class Built from Mutable Objects

```java
@Immutable
public final class ThreeStooges {
    private final Set<String> stooges = new HashSet<>();

    public ThreeStooges() {
        stooges.add("Moe");
        stooges.add("Larry");
        stooges.add("Curly");
    }

    public boolean isStooge(String name) {
        return stooges.contains(name);
    }
}
```

An immutable **object** differs from an immutable **reference**: you can still update state by replacing the object with a new instance.

### Final Fields

Final fields can't be reassigned (though referenced mutable objects can change). Under the Java Memory Model they also provide **initialization safety**, so immutable objects can be shared without synchronization.

### Immutable Holder with `volatile`

To act atomically on related data, consider an immutable holder class:

```java
@Immutable
class OneValueCache {
    private final BigInteger lastNumber;
    private final BigInteger[] lastFactors;

    public OneValueCache(BigInteger i, BigInteger[] factors) {
        lastNumber = i;
        lastFactors = factors == null ? null : Arrays.copyOf(factors, factors.length);
    }

    public BigInteger[] getFactors(BigInteger i) {
        if (lastNumber == null || !lastNumber.equals(i))
            return null;
        return Arrays.copyOf(lastFactors, lastFactors.length);
    }
}

@ThreadSafe
public class VolatileCachedFactorizer implements Servlet {
    private volatile OneValueCache cache = new OneValueCache(null, null);

    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = cache.getFactors(i);
        if (factors == null) {
            factors = factor(i);
            cache = new OneValueCache(i, factors);
        }
        encodeIntoResponse(resp, factors);
    }
}
```

It is thread-safe **without explicit locking**:

- The holder is immutable, so cache operations can't interfere
- The `volatile` reference makes a new cache immediately visible
- Each code path accesses the `cache` field only once

## Composing Objects

We want to compose thread-safe components into larger programs without analyzing every memory access. **Encapsulation** lets you verify a class's thread safety without examining the whole program.

To design a thread-safe class:

1. Identify the variables that form the object's state
2. Identify the invariants that constrain them
3. Establish a policy for managing concurrent access to the state

## Task Execution

### Executing Tasks in Threads

Start by identifying **task boundaries**. Ideally, tasks are independent (no reliance on other tasks' state, results or side effects), so they can run in parallel given enough processors.

Server applications should offer:

- **Good throughput:** serve many users, lowering cost per user
- **Good responsiveness:** users get answers quickly
- **Graceful degradation:** slow down under overload rather than fall over

Sensible task boundaries plus a sensible execution policy help achieve these.

### Sequential Execution

The simplest policy runs tasks one at a time in a single thread. Here each task is an HTTP request on port 80.

```java
class SingleThreadWebServer {
    public static void main(String[] args) throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (true) {
            Socket connection = socket.accept();
            handleRequest(connection);
        }
    }
}
```

It is simple and correct, but handles only one request at a time. New connections wait until the current request finishes and `accept` is called again. This works only if `handleRequest` returns almost immediately, which is not true of real web servers.

### Thread-per-Task

Create a new thread for each request:

```java
class ThreadPerTaskWebServer {
    public static void main(String[] args) throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (true) {
            Socket connection = socket.accept();
            new Thread(() -> handleRequest(connection)).start();
        }
    }
}
```

Consequences:

1. The main loop accepts new connections before earlier requests finish (better responsiveness).
2. Requests can run in parallel, improving throughput with multiple processors or when tasks block (I/O, locks, resources).
3. Task code **must be thread-safe**, since it runs concurrently.

This beats sequential execution under light to moderate load, as long as requests don't arrive faster than the server can handle them.

### Why Unbounded Thread Creation Fails

It works in prototypes but fails in production:

1. **Lifecycle overhead:** creating and destroying threads costs time and JVM/OS work, which adds up for frequent, lightweight requests.
2. **Resource consumption:** threads use memory. Beyond what the CPUs can run, idle threads add GC pressure and CPU contention, hurting performance.
3. **Stability:** the platform, JVM settings and stack size limit the thread count. Exceeding it usually throws `OutOfMemoryError`, which is risky to recover from.

The core problem: only the request rate limits thread creation, so heavy traffic (malicious or ordinary) can crash the server. **Cap the thread count** (e.g. with a thread pool) and load-test that the cap holds.

## The Executor Framework

Tasks are logical units of work; threads run them asynchronously. Sequential execution gives poor responsiveness and throughput, while thread-per-task gives poor resource management.

Just as bounded queues protect memory, thread pools bound threads. The primary abstraction for task execution in Java is not `Thread` but `Executor`:

```java
public interface Executor {
    void execute(Runnable command);
}
```

`Executor`:

- **Decouples task submission from execution**, with tasks described as `Runnable`
- Supports many execution policies
- Its implementations add lifecycle support and hooks for statistics, management and monitoring
- Follows the **producer-consumer** pattern: submitters produce work, executing threads consume it

### Web Server Using Executor

```java
public class TaskExecutionWebServer {
    private static final int NTHREADS = 100;
    private static final Executor executor = Executors.newFixedThreadPool(NTHREADS);

    public static void main(String[] args) throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (true) {
            Socket connection = socket.accept();
            executor.execute(() -> handleRequest(connection));
        }
    }
}
```

Behavior changes by swapping the `Executor`, without touching submission code. Executor setup happens once and is easy to expose as deployment configuration; submission code tends to be scattered across the program.

```java
// Behaves like ThreadPerTaskWebServer
public class ThreadPerTaskExecutor implements Executor {
    public void execute(Runnable r) {
        new Thread(r).start();
    }
}

// Behaves like SingleThreadWebServer: runs synchronously in the caller
public class WithinThreadExecutor implements Executor {
    public void execute(Runnable r) {
        r.run();
    }
}
```

### Execution Policies

An execution policy defines the "what, where, when and how" of execution:

1. Which thread runs a task?
2. In what order (FIFO, LIFO, priority)?
3. How many tasks run concurrently?
4. How many may be queued?
5. Under overload, which task is rejected, and how is the application notified?
6. What happens before and after each task?

Policies are a **resource management tool**: the best one depends on hardware and quality-of-service needs. Limiting concurrency prevents resource exhaustion and contention, and separating policy from submission lets you match it to the hardware at deployment.

> If you write `new Thread(runnable).start()` and may later want a different policy, use an `Executor` instead.

### Thread Pools

A thread pool is a set of reusable worker threads bound to a work queue. Each worker takes a task, runs it and waits for the next.

**Benefits over thread-per-task:**

- **Lower overhead:** thread creation cost is spread across tasks
- **Faster response:** a worker is often already waiting
- **Resource control:** a tuned size keeps CPUs busy without exhausting memory
- **Stability:** more graceful degradation under load
- **Manageability:** easier tuning, monitoring, logging and error reporting

| `Executors` factory       | Behavior                                                       |
| ------------------------- | -------------------------------------------------------------- |
| `newFixedThreadPool`      | Grows to a fixed size and holds it; replaces dead threads      |
| `newCachedThreadPool`     | Grows and shrinks with demand; no upper limit                  |
| `newSingleThreadExecutor` | One worker (replaced if it dies); runs tasks in FIFO order     |
| `newScheduledThreadPool`  | Fixed core size; supports delayed and periodic tasks           |

The fixed and cached factories are backed by `ThreadPoolExecutor`, which you can also configure directly.

**Caveat: a bounded pool is not a bounded queue.** `newFixedThreadPool` uses an unbounded queue, so sustained overload can still exhaust memory. In production, consider a bounded queue with a rejection policy:

```java
ExecutorService exec = new ThreadPoolExecutor(
        100, 100,
        0L, TimeUnit.MILLISECONDS,
        new ArrayBlockingQueue<>(1000),
        new ThreadPoolExecutor.CallerRunsPolicy()); // submitter runs the task when full
```

### Executor Lifecycle

The JVM can't exit while non-daemon threads are running, so shut down an `Executor` when done. `ExecutorService` manages this.

**Running → Shutting down → Terminated**

```java
public interface ExecutorService extends Executor {
    void shutdown();
    List<Runnable> shutdownNow();
    boolean isShutdown();
    boolean isTerminated();
    boolean awaitTermination(long timeout, TimeUnit unit)
        throws InterruptedException;
    // ... plus task submission methods
}
```

| Method               | Behavior                                                        |
| -------------------- | --------------------------------------------------------------- |
| `shutdown()`         | Graceful: rejects new tasks, finishes running and queued ones   |
| `shutdownNow()`      | Abrupt: tries to cancel running tasks; returns unstarted ones   |
| `isShutdown()`       | `true` once shutdown has begun                                  |
| `isTerminated()`     | `true` once all tasks have finished after shutdown              |
| `awaitTermination()` | Blocks until termination, timeout or interrupt                  |

Tasks submitted after shutdown go to the rejection handler, which by default throws `RejectedExecutionException`. (`CallerRunsPolicy` silently discards them.)

```java
class LifecycleWebServer {
    private final ExecutorService exec = ...;

    public void start() throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (!exec.isShutdown()) {
            try {
                Socket conn = socket.accept();
                exec.execute(() -> handleRequest(conn));
            } catch (RejectedExecutionException e) {
                if (!exec.isShutdown())
                    log("task submission rejected", e);
            }
        }
    }

    public void stop() { exec.shutdown(); }

    void handleRequest(Socket connection) {
        Request req = readRequest(connection);
        if (isShutdownRequest(req))
            stop();
        else
            dispatchRequest(req);
    }
}
```

**Caveats:**

- `stop()` doesn't unblock `socket.accept()`, so the loop exits only after another connection arrives. Fix: close the server socket in `stop()` and handle the `SocketException`.
- `shutdownNow()` can't force threads to stop; tasks must respond to interruption.
- Since Java 19, `ExecutorService` is `AutoCloseable`, so try-with-resources shuts it down and waits.

### Delayed and Periodic Tasks

- **`Timer`:** runs **deferred** and **periodic** tasks, but has drawbacks.
- **Replacement:** use `ScheduledThreadPoolExecutor` instead.
- **How to create it:**
  - its constructor
  - the `newScheduledThreadPool` factory method

**Timer's Single-Thread Limitation**

- **Cause:** `Timer` uses **one thread** for all tasks, so a slow task can upset the timing of others.
- **Example:** a task due every 10 ms is held up by a 40 ms task. The result depends on its scheduling:
  - **Fixed rate:** it runs 4 times in quick succession.
  - **Fixed delay:** it misses 4 runs.
- **Solution:** scheduled thread pools can use **multiple threads** for deferred and periodic tasks.

**Timer's Exception Problem**

- **Cause:** `Timer` does not catch **unchecked exceptions** thrown by a `TimerTask`.
- **Effect:** the timer thread **terminates** and is not restarted. `Timer` wrongly assumes it was cancelled.
- **Result:**
  - scheduled tasks that have not run yet never run
  - new tasks cannot be scheduled
- **Name:** this is called **thread leakage** (see Section 7.3 for ways to avoid it).

**The `OutOfTime` Example**

```java
public class OutOfTime {
    public static void main(String[] args) throws Exception {
        Timer timer = new Timer();
        timer.schedule(new ThrowTask(), 1);
        SECONDS.sleep(1);
        timer.schedule(new ThrowTask(), 1);
        SECONDS.sleep(5);
    }
    static class ThrowTask extends TimerTask {
        public void run() { throw new RuntimeException(); }
    }
}
```

- **Shows:** how one failed task also affects the next caller that submits a task.
- **Expected:** the program runs for 6 seconds and exits.
- **Actual:** it terminates after 1 second with `IllegalStateException: Timer already cancelled`.
- **Recommendation:** `ScheduledThreadPoolExecutor` handles ill-behaved tasks properly, so there is little reason to use `Timer` in Java 5.0 or later.

**Building Your Own Scheduler with `DelayQueue`**

- **What it is:** a `BlockingQueue` that provides the scheduling functionality of `ScheduledThreadPoolExecutor`.
- **Holds:** `Delayed` objects, each with a delay time.
- **Taking elements:** only after their delay has expired.
- **Order:** elements are returned by their delay time.

### Finding Exploitable Parallelism

The **Executor framework** makes it easy to choose an **execution policy**, but each task must first be expressed as a `Runnable`. In most server applications the natural task is a single client request. The boundaries are often less obvious in desktop applications, and some servers, such as database servers, can also run work in parallel **within** one request.

To explore this, the section builds several versions of a browser's **page renderer**, each with a different degree of concurrency. The renderer turns an HTML page into an **image buffer**, and for simplicity the page is assumed to contain only marked-up text and images with preset dimensions and URLs.

#### Example: Sequential Page Renderer

The simplest renderer processes the HTML document **sequentially**, drawing text as it is encountered and fetching and drawing each image when its reference appears. It is easy to implement and visits each element only once, without even buffering the document, but users may have to wait a long time before all the text appears.

A better, though still sequential, approach renders all the **text first** and leaves rectangular **placeholders** for the images. It then downloads the images and draws them into those spaces. This approach is shown in `SingleThreadRenderer`.

Downloading an image is mostly **waiting for I/O**, during which the CPU does little work. Sequential rendering can therefore **underutilize the CPU** and keep the user waiting longer than necessary. Splitting the work into **independent tasks** that run concurrently improves both CPU use and responsiveness.

```java
public class SingleThreadRenderer {
    void renderPage(CharSequence source) {
        renderText(source);
        List<ImageData> imageData = new ArrayList<ImageData>();
        for (ImageInfo imageInfo : scanForImageInfo(source))
            imageData.add(imageInfo.downloadImage());
        for (ImageData data : imageData)
            renderImage(data);
    }
}
```

#### Result-Bearing Tasks: `Callable` and `Future`

`Runnable.run` can't return a value or throw checked exceptions; it can only use side effects (logs, shared data). For deferred computations (database queries, network fetches, heavy calculations), use `Callable`, whose `call` returns a value and may throw. `Executors` can wrap `Runnable`, `PrivilegedAction` and others as a `Callable`.

```java
public interface Callable<V> {
    V call() throws Exception;
}

public interface Future<V> {
    boolean cancel(boolean mayInterruptIfRunning);
    boolean isCancelled();
    boolean isDone();
    V get() throws InterruptedException, ExecutionException,
        CancellationException;
    V get(long timeout, TimeUnit unit)
        throws InterruptedException, ExecutionException,
               CancellationException, TimeoutException;
}
```

**Task lifecycle:** created → submitted → started → completed. It only moves forward, and a completed task stays completed.

**Cancellation:**

- Submitted but not started: can always be cancelled
- Started: can be cancelled only if it responds to interruption
- Completed: no effect

**`Future.get`** blocks until the task completes, or returns/throws immediately if it already has:

- Success: returns the result
- Task threw an exception: throws `ExecutionException` (use `getCause()` for the original)
- Task cancelled: throws `CancellationException`

**Creating a `Future`:**

- Use any `ExecutorService.submit` method with a `Runnable` or `Callable`
- Instantiate a `FutureTask` yourself; it is a `Runnable`, so submit it to an `Executor` or call `run()` directly
- Since Java 6, subclasses of `AbstractExecutorService` can override `newTaskFor` to control which `Future` is created:

```java
protected <T> RunnableFuture<T> newTaskFor(Callable<T> task) {
    return new FutureTask<T>(task);
}
```

**Safe publication** (Section 3.5): submitting a task safely publishes it to the executing thread, and setting a `Future`'s result safely publishes it to any thread that calls `get`.

### Page Renderer with `Future`

A first step toward a concurrent page renderer is to split it into two tasks: **render text** (CPU-bound) and **download all images** (I/O-bound). Because the two differ this way, it may help even on a single CPU.

The image download is submitted as a `Callable`. The main thread renders text, then calls `Future.get` for the images. They may already be ready; if not, the download at least got a head start.

```java
public class FutureRenderer {
    private final ExecutorService executor = ...;

    void renderPage(CharSequence source) {
        final List<ImageInfo> imageInfos = scanForImageInfo(source);
        Callable<List<ImageData>> task = () -> {
            List<ImageData> result = new ArrayList<>();
            for (ImageInfo imageInfo : imageInfos)
                result.add(imageInfo.downloadImage());
            return result;
        };

        Future<List<ImageData>> future = executor.submit(task);
        renderText(source);

        try {
            List<ImageData> imageData = future.get();
            for (ImageData data : imageData)
                renderImage(data);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt(); // restore interrupted status
            future.cancel(true);                // result no longer needed
        } catch (ExecutionException e) {
            throw launderThrowable(e.getCause());
        }
    }
}
```

- `get` handles the task's state, so the caller doesn't need to track it
- Task submission and result retrieval safely publish data, making this thread-safe
- Exceptions cover two cases: the task failed, or the waiting thread was interrupted (see Sections 5.4 and 5.5.2)

Users see text sooner, but still wait for **all** images. Showing each image as it arrives would be better.

### Limits of Parallelizing Heterogeneous Tasks

Splitting *different* kinds of work across threads often yields little:

- **Poor scaling:** one person washing dishes and one drying works well, but extra helpers have no obvious role
- **Unequal task sizes:** if task A takes 10× as long as B, running them in parallel cuts total time by only about 9%
- **Coordination overhead:** the parallel gain must outweigh it

In `FutureRenderer`, if text renders much faster than images download, performance is close to sequential but the code is far more complex. Two threads can at best double the speed (see also Sections 11.4.2 and 11.4.3).

> **The real payoff comes from many independent, homogeneous tasks processed concurrently.**

### `CompletionService`: Executor Meets `BlockingQueue`

To get results from a batch as they finish, you could keep every `Future` and poll with a zero timeout, but that is tedious. A `CompletionService` does it for you:

- Submit `Callable` tasks to it
- Use `take` (blocks) or `poll` (doesn't block) to get completed `Future`s

`ExecutorCompletionService` implements it, delegating execution to an `Executor`. Each task is wrapped in a `QueueingFuture`, whose `done` method (called on completion) puts the result on a `BlockingQueue`:

```java
private class QueueingFuture<V> extends FutureTask<V> {
    QueueingFuture(Callable<V> c) { super(c); }
    QueueingFuture(Runnable t, V r) { super(t, r); }

    protected void done() {
        completionQueue.add(this);
    }
}
```

### Page Renderer with `CompletionService`

Give each image its own task. This improves:

- **Total runtime:** images download in parallel
- **Responsiveness:** each image renders as soon as it arrives

```java
public class Renderer {
    private final ExecutorService executor;

    Renderer(ExecutorService executor) { this.executor = executor; }

    void renderPage(CharSequence source) {
        final List<ImageInfo> info = scanForImageInfo(source);
        CompletionService<ImageData> completionService =
                new ExecutorCompletionService<>(executor);
        for (final ImageInfo imageInfo : info)
            completionService.submit(() -> imageInfo.downloadImage());

        renderText(source);

        try {
            for (int t = 0, n = info.size(); t < n; t++) {
                Future<ImageData> f = completionService.take();
                renderImage(f.get());
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (ExecutionException e) {
            throw launderThrowable(e.getCause());
        }
    }
}
```

Several `ExecutorCompletionService`s can share one `Executor`. Each acts as a **handle for a batch**, as a `Future` does for one task. Count the submissions and retrieve that many results to know the batch is done.

### Time Limits on Tasks

Some results are useless if late. For example, show a default ad if the ad server doesn't respond within two seconds, or render a portal page without slow data sources.

Two concerns:

1. **Don't wait past the budget:** timed `Future.get` returns when the result is ready, or throws `TimeoutException`
2. **Stop wasted work:** the task can enforce its own budget, or you can cancel it on timeout (it must be cancellable; see Chapter 7)

```java
Page renderPageWithAd() throws InterruptedException {
    long endNanos = System.nanoTime() + TIME_BUDGET;
    Future<Ad> f = exec.submit(new FetchAdTask());

    // Render the page while waiting for the ad
    Page page = renderPageBody();
    Ad ad;
    try {
        // Wait only for the remaining budget
        long timeLeft = endNanos - System.nanoTime();
        ad = f.get(timeLeft, TimeUnit.NANOSECONDS);
    } catch (ExecutionException e) {
        ad = DEFAULT_AD;
    } catch (TimeoutException e) {
        ad = DEFAULT_AD;
        f.cancel(true); // true = interrupt the thread if running
    }
    page.setAd(ad);
    return page;
}
```

A negative `timeLeft` is treated as zero, so it needs no special handling.

### Travel Reservation Portal: `invokeAll`

A portal fetches bids from many airlines, hotels and car rental companies (via web service, database, EDI, etc.). Rather than wait for the slowest, show what arrives within the budget and omit the rest or show a placeholder.

Each bid is independent, so it makes a natural task. You could submit them one by one and call timed `get` on each, but `invokeAll` is easier:

- Takes a collection of tasks and returns `Future`s **in the same order** (by the task collection's iterator)
- The timed version returns when all tasks complete, the timeout expires, or the caller is interrupted
- Unfinished tasks are cancelled on timeout
- On return, each task has completed (normally or with an exception) or been cancelled

```java
private class QuoteTask implements Callable<TravelQuote> {
    private final TravelCompany company;
    private final TravelInfo travelInfo;
    ...

    public TravelQuote call() throws Exception {
        return company.solicitQuote(travelInfo);
    }
}

public List<TravelQuote> getRankedTravelQuotes(
        TravelInfo travelInfo, Set<TravelCompany> companies,
        Comparator<TravelQuote> ranking, long time, TimeUnit unit)
        throws InterruptedException {
    List<QuoteTask> tasks = new ArrayList<>();
    for (TravelCompany company : companies)
        tasks.add(new QuoteTask(company, travelInfo));

    List<Future<TravelQuote>> futures = exec.invokeAll(tasks, time, unit);

    List<TravelQuote> quotes = new ArrayList<>(tasks.size());
    Iterator<QuoteTask> taskIter = tasks.iterator();
    for (Future<TravelQuote> f : futures) {
        QuoteTask task = taskIter.next();
        try {
            quotes.add(f.get());
        } catch (ExecutionException e) {
            quotes.add(task.getFailureQuote(e.getCause()));
        } catch (CancellationException e) {
            quotes.add(task.getTimeoutQuote(e));
        }
    }
    Collections.sort(quotes, ranking);
    return quotes;
}
```

### Summary

- Structuring applications around tasks simplifies development and enables concurrency
- `Executor` decouples submission from execution policy; prefer it to creating threads yourself
- Sensible **task boundaries** are key: sometimes obvious, sometimes analysis is needed to find finer-grained parallelism