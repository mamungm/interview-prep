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

### Race condition

A **race condition** happens when the result depends on the timing of threads that share changeable data.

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

Two calls were made, but `count` went up only once:

- **Duplicate value:** both threads got 5
- **Lost update:** `count` is 6 instead of 7

**Fix:** allow only one thread in the method at a time.

```java
synchronized int next() {
    return count++;
}
```

Or use `AtomicInteger`:

```java
private final AtomicInteger count = new AtomicInteger();

int next() {
    return count.getAndIncrement();
}
```

**Visibility:** without synchronization, one thread may not see another's change. Both fixes above solve this too. `volatile` solves only visibility, so `count++` stays unsafe.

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

```{note}
Java 21 introduced virtual threads, which make the one-thread-per-request style far cheaper. The safety rules above still apply to them.
```

## Thread Safety

Code is **thread-safe** if it behaves correctly when multiple threads run it, however their execution interleaves: no corrupted data, lost updates or unpredictable results.

### Not thread-safe:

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
    LA["A"] ~~~ A1["count → 5"] --> A2["5 + 1 → 6"] --> A3["count = 6"]
    LB["B"] ~~~ S[" "] --> B1["count → 5"] --> B2["5 + 1 → 6"] --> B3["count = 6"]

    classDef label fill:none,stroke:none,font-weight:bold
    classDef blank fill:none,stroke:none
    class LA,LB label
    class S blank
```

**What happens**

1. Thread A reads `count` as 5.
2. Thread B also reads 5, before A has written its result.
3. Both threads add 1 and get 6.
4. Both write 6 back to `count`.

**Expected:** 7
**Actual:** 6, so one update is lost.

**Why**

`count++` looks like a single operation, but it is three: **read, modify, write**. Another thread can run between these steps.

### Thread-safe:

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

### Fix for the `CountingFactorizer`: `AtomicLong`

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

### Race Condition in Lazy Initialization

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

Threads A and B call `getInstance` together. A sees `null` and creates an `ExpensiveObject`. Whether B also sees `null` depends on scheduling and on how long A takes to create the object and set the field. If B does, the two callers may get **different instances**, although `getInstance` should always return the same one.

Race conditions don't always cause failure, since unlucky timing is also required, but the damage can be serious. If `LazyInit` creates an application-wide registry, multiple instances could lose registrations or give activities inconsistent views of the registered objects.

**Use double-checked locking** to fix the race condition in lazy initialization

```java
public class LazyInit {
    private volatile ExpensiveObject instance;   // volatile is required

    public ExpensiveObject getInstance() {
        if (instance == null) {                  // 1st check: no lock
            synchronized (this) {
                if (instance == null) {          // 2nd check: with lock
                    instance = new ExpensiveObject();
                }
            }
        }
        return instance;
    }
}
```

- **Second check:** two threads can both pass the first check. The second one stops the later thread from creating another object.
- **volatile:** without it, a thread could see a reference to an object that isn't fully initialized.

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

- Every Java object can act as a lock, called an **intrinsic** or **monitor lock**.
- The lock is acquired on entering the block and released on exit, whether **normally** or by **exception**. Entering a block or method guarded by it is the only way to acquire it.
- It is a **mutex**: only one thread owns it at a time. If A wants a lock held by B, A blocks until B releases it, forever if B never does.
- Blocks guarded by the same lock are therefore atomic with respect to each other: as in transactions, the statements appear to run as one indivisible unit.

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

```java
import java.util.concurrent.locks.ReentrantLock;
import java.util.concurrent.TimeUnit;

public class Counter {
    private final ReentrantLock lock = new ReentrantLock();
    private int count = 0;

    public boolean increment() throws InterruptedException {
        if (!lock.tryLock(1, TimeUnit.SECONDS)) {
            return false;            // still busy after 1 second
        }
        try {
            count++;
            return true;
        } finally {
            lock.unlock();
        }
    }
}
```
- Waits for 1 second, if it cannot acquire the lock then it returns `false`, acquires the lock otherwise and unlock inside `finally`
- Unlock only if you got the lock. Calling `unlock()` without holding it throws `IllegalMonitorStateException`, which is why the try starts after the check.
- Check the return value. If the caller ignores `false`, that increment is silently lost. If every increment must count, use `lock()` as in your original.

### Guarding State with Locks

- Every access to a shared mutable variable (**reads as well as writes**) must hold the same lock. The variable is then *guarded by* that lock.
- Guard each such variable with exactly one lock, and make clear to maintainers which one.
- A common convention: encapsulate mutable state in an object and synchronize every access on its intrinsic lock.
- All variables in one invariant must be guarded by the **same** lock.

```java
// BROKEN: the write is locked, the read is not
class BrokenCounter {
    private long count;

    public synchronized void increment() { count++; }
    public long get() { return count; }   // may see a stale value
}

// CORRECT: both use the same lock
class SafeCounter {
    private long count;   // guarded by "this"

    public synchronized void increment() { count++; }
    public synchronized long get() { return count; }
}
```

### Liveness and Performance

`CachedFactorizer` uses two short `synchronized` blocks: one for the **check-then-act** on the cache, one for updating 
the cached number and factors. The slow factoring runs outside the lock.

It stays thread-safe by locking only while it touches shared state, not while it does the slow work.
The shared state is `lastNumber`, `lastFactors`, `hits` and `cacheHits`, all guarded by `this`. `i` and `factors` are 
local variables, so each thread has its own and they need no lock.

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

```java
public class Visibility {
    private static volatile boolean ready;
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

An immutable object never changes once it is built. If nothing changes, threads have nothing to race over, so it is 
**always thread-safe** and needs no locks.

Think of a printed photo. Any number of people can look at it at once. To get a different picture, you print a new one.

### Definition

An object is immutable if:

1. Its state cannot be modified after construction
2. All its fields are `final`
3. It is properly constructed (`this` does not escape during construction)

Its invariants are established once, by the constructor.

```{note}
`final` fields alone are not enough, because they can reference mutable objects.
```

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

The `HashSet` *can* be changed, but **nobody is able to change it**:

- The set is `private`, so outside code cannot reach it.
- It is filled only in the constructor.
- No method adds or removes names, or hands the set out.
- The class is `final`, so a subclass cannot add changeable state.

What matters is whether the object's visible state can change, not whether everything inside it is an immutable type.

#### How each rule breaks

##### No changes after construction

```java
public Set<String> getStooges() { return stooges; }   // BROKEN
```

A caller can now run `getStooges().add("Shemp")`. Return `Set.copyOf(stooges)` instead.

##### Fields are `final`

`final` means the field always points to the same object. It does **not** freeze that object, so `final` fields alone are not enough.

```java
private final Set<String> stooges = new HashSet<>();

stooges = new HashSet<>();   // compile error: cannot repoint
stooges.add("Shemp");        // allowed: the set itself changes
```

`final` also helps with threading: once the constructor finishes properly, other threads see the field correctly without synchronization.

##### `this` does not escape during construction

```java
public ThreeStooges(Registry registry) {
    registry.register(this);   // BROKEN: others can see a half-built object
    stooges.add("Moe");
}
```

Another thread could call `isStooge("Moe")` before "Moe" has been added.

### Immutable object vs. immutable reference

The *object* never changes, but a *variable* can be moved to point at a new one.

```java
import java.util.Set;

record Team(Set<String> members) {
    Team { members = Set.copyOf(members); }   // private unchangeable copy
}

class TeamHolder {
    private volatile Team team = new Team(Set.of("Moe", "Larry"));

    Team get() { return team; }

    void replace(Set<String> names) {
        team = new Team(names);   // swap in a new object
    }
}
```

A thread sees either the old team or the new one, never a half-updated one. `volatile` makes sure readers see the swap.

This works because `replace` does not depend on the old value. If the new team were built **from** the old one (such as adding a member), two threads could overwrite each other's update. Use a lock or `AtomicReference.updateAndGet` in that case.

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

Just as bounded queues protect memory, thread pools bound threads. Thread pools offer the same benefit for thread management, and `java.util.concurrent` provides a flexible thread
pool implementation as part of the `Executor` framework. The primary abstraction for task execution in Java is not `Thread` but `Executor`:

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

Using an `Executor` makes it easy to build a web server. `TaskExecutionWebServer` replaces manual thread creation 
with a fixed pool of 100 threads.

The main benefit is that **submitting a task is separated from executing it**.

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

The value of decoupling submission from execution is that it lets you easily specify, and subsequently change without
great difficulty, the execution policy for a given class of tasks. An execution policy defines the "what, where, when and how" of execution:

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

Moving from one thread per task to a thread pool makes the web server much more stable. It no longer fails under heavy load and 
degrades more gracefully, because it doesn't create thousands of threads competing for CPU and memory. Using an `Executor` also 
makes it far easier to add tuning, monitoring, logging and error reporting.

```java
ExecutorService exec = new ThreadPoolExecutor(
        100, 100,
        0L, TimeUnit.MILLISECONDS,
        new ArrayBlockingQueue<>(1000),
        new ThreadPoolExecutor.CallerRunsPolicy()); // submitter runs the task when full
```

**Constructor arguments**

| Argument | Parameter | Meaning |
|---|---|---|
| `100` | `corePoolSize` | Threads the pool keeps once they've been created |
| `100` | `maximumPoolSize` | Upper limit on threads. Same as core, so the pool is fixed-size |
| `0L, TimeUnit.MILLISECONDS` | `keepAliveTime`, `unit` | Idle time allowed for threads above the core size. No effect here |
| `new ArrayBlockingQueue<>(1000)` | `workQueue` | Holds at most 1000 waiting tasks |
| `CallerRunsPolicy()` | `handler` | What to do when threads and queue are all full |

**How a task is handled**

When you call `exec.execute(task)`:

1. If fewer than 100 threads exist, a new thread is started to run the task.
2. Otherwise, the task is added to the queue.
3. If the queue is full, the pool adds threads up to the maximum (already reached here).
4. The task is then rejected, and `CallerRunsPolicy` makes the submitting thread run it.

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

- `stop()` doesn't unblock `socket.accept()`, so the loop exits only after another connection arrives. **Fix:** close the server socket in `stop()` and handle the `SocketException`.
- `shutdownNow()` can't force threads to stop; tasks must respond to interruption.
- Since Java 19, `ExecutorService` is `AutoCloseable`, so try-with-resources shuts it down and waits.

Updated implementation

```java
class LifecycleWebServer {
    private final ExecutorService exec = ...;
    private final ServerSocket socket;

    LifecycleWebServer() throws IOException {
        socket = new ServerSocket(80);
    }

    public void start() throws IOException {
        while (!exec.isShutdown()) {
            try {
                Socket conn = socket.accept();
                try {
                    exec.execute(() -> handleRequest(conn));
                } catch (RejectedExecutionException e) {
                    conn.close();   // no task will handle it, so close it here
                    if (!exec.isShutdown())
                        log("task submission rejected", e);
                }
            } catch (SocketException e) {
                if (!exec.isShutdown())
                    throw e;        // a real error, not our shutdown
            }
        }
    }

    public void stop() {
        exec.shutdown();            // first, so start() sees the shutdown
        try {
            socket.close();         // then unblock accept()
        } catch (IOException e) {
            log("error closing server socket", e);
        }
    }

    void handleRequest(Socket connection) {
        Request req = readRequest(connection);
        if (isShutdownRequest(req))
            stop();
        else
            dispatchRequest(req);
    }
}
```

### Delayed and Periodic Tasks

The `Timer` manages the execution of deferred ("run this task in 100 ms") and periodic ("run this task every 10
ms") tasks. However, `Timer` has some drawbacks, and `ScheduledThreadPoolExecutor` should be thought of as its
replacement.

**`Timer`'s Single-Thread Limitation**

A `Timer` creates only a single thread for executing timer tasks. If a timer task takes too long to run, the timing accuracy
of other `TimerTasks` can suffer. If a recurring `TimerTask` is scheduled to run every 10 ms and another Timer-Task takes
40 ms to run, the recurring task either gets called four times in rapid succession after the long‐running task completes, 
or "misses" four invocations completely.

Scheduled thread pools address this limitation by letting you provide multiple threads for executing deferred and periodic tasks.

**Timer's Exception Problem**

Another problem with `Timer` is that it behaves poorly if a `TimerTask` throws an unchecked exception. The Timer thread
doesn't catch the exception, so an unchecked exception thrown from a `TimerTask` terminates the timer thread. `Timer`
also doesn't resurrect the thread in this situation; instead, it erroneously assumes the entire `Timer` was cancelled.

In this case, `TimerTask`s that are already scheduled but not yet executed are never run, and new tasks cannot be scheduled.
This problem is called "thread leakage".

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

## Cancellation and Shutdown

Starting tasks and threads is easy; stopping them **safely, quickly and reliably** is not. Java has no safe way to force a thread to stop. It offers **interruption**, a cooperative mechanism by which one thread *asks* another to stop.

Cooperation is needed because an immediate stop could leave shared data inconsistent. The code being cancelled knows best how to clean up.

### Task Cancellation

A task is **cancellable** if outside code can move it to completion before it would finish normally.

| Reason               | Example                                                              |
| -------------------- | -------------------------------------------------------------------- |
| User request         | A "Cancel" button, or a management interface such as JMX             |
| Time limit           | Search for a fixed time, keep the best answer found                  |
| Application event    | One task finds a solution, so the others stop                        |
| Error                | A crawler finds the disk full, so crawling tasks stop (and may save state) |
| Shutdown             | Queued and running work must be finished or cancelled                |

A cancellable task needs a **cancellation policy**:

1. **How** other code requests cancellation
2. **When** the task checks for the request
3. **What** it does in response

The simplest mechanism is a `volatile` flag that the task polls.

```java
@ThreadSafe
public class PrimeGenerator implements Runnable {
    @GuardedBy("this")
    private final List<BigInteger> primes = new ArrayList<>();
    private volatile boolean cancelled;

    public void run() {
        BigInteger p = BigInteger.ONE;
        while (!cancelled) {
            p = p.nextProbablePrime();
            synchronized (this) {
                primes.add(p);
            }
        }
    }

    public void cancel() { cancelled = true; }

    public synchronized List<BigInteger> get() {
        return new ArrayList<>(primes);
    }
}
```

Running it for about one second:

```java
List<BigInteger> aSecondOfPrimes() throws InterruptedException {
    PrimeGenerator generator = new PrimeGenerator();
    new Thread(generator).start();
    try {
        SECONDS.sleep(1);
    } finally {
        generator.cancel();   // runs even if sleep is interrupted
    }
    return generator.get();
}
```

#### Interruption

A flag fails if the task is **blocked**: it never gets back to the check.

```java
// Don't do this
class BrokenPrimeProducer extends Thread {
    private final BlockingQueue<BigInteger> queue;
    private volatile boolean cancelled = false;

    BrokenPrimeProducer(BlockingQueue<BigInteger> queue) { this.queue = queue; }

    public void run() {
        try {
            BigInteger p = BigInteger.ONE;
            while (!cancelled)
                queue.put(p = p.nextProbablePrime());  // may block forever
        } catch (InterruptedException consumed) { }
    }

    public void cancel() { cancelled = true; }
}
```

If the consumer stops taking primes and the queue fills, the producer stays stuck in `put` and never sees `cancelled`.

Each thread has a boolean **interrupted status**:

| `Thread` method        | Behavior                                                          |
| ---------------------- | ----------------------------------------------------------------- |
| `interrupt()`          | Sets the target thread's interrupted status                       |
| `isInterrupted()`      | Returns the target thread's status                                |
| `interrupted()` (static) | **Clears** the current thread's status and returns the old value |

- Blocking methods such as `sleep`, `wait` and `join` respond by **clearing the status** and throwing `InterruptedException`.
- If the thread isn't blocked, the status stays set ("sticky") until someone clears it.

> Calling `interrupt` does not stop the target thread. It only delivers the request.

> **Interruption is usually the most sensible way to implement cancellation.**

The fix:

```java
class PrimeProducer extends Thread {
    private final BlockingQueue<BigInteger> queue;

    PrimeProducer(BlockingQueue<BigInteger> queue) { this.queue = queue; }

    public void run() {
        try {
            BigInteger p = BigInteger.ONE;
            while (!Thread.currentThread().isInterrupted())
                queue.put(p = p.nextProbablePrime());
        } catch (InterruptedException consumed) {
            /* Allow thread to exit */
        }
    }

    public void cancel() { interrupt(); }
}
```

The loop test isn't strictly needed, since `put` detects interruption, but it avoids starting a long prime search after a cancel request.

#### Interruption Policies

An **interruption policy** says how a thread reacts to interruption: what it does, what work is atomic, and how quickly it responds. The most sensible policy is to exit as soon as practical, clean up, and possibly notify the owner.

**Tasks and threads are different.** A task *borrows* a thread, for example from a pool. One interrupt may mean both "cancel this task" and "shut down this worker".

- Task code should **preserve the interrupted status** so the thread's owner can act on it:

  ```java
  Thread.currentThread().interrupt();
  ```

- A task may delay its response, for example to finish an update, and then report the interruption.

> **Don't interrupt a thread unless you know what interruption means to it.** Only its owner should interrupt it.

#### Responding to Interruption

When an interruptible method throws `InterruptedException`, either:

1. **Propagate it**, making your method interruptible too, or
2. **Restore the status** so code higher up can handle it (for example inside a `Runnable`)

```java
BlockingQueue<Task> queue;

public Task getNextTask() throws InterruptedException {
    return queue.take();
}
```

> Only code that implements a thread's interruption policy may swallow an interrupt. General-purpose task and library code never should.

A task that **can't be cancelled** but calls interruptible methods should retry, and restore the status only on the way out. Restoring it at once would make `take` throw again, looping forever.

```java
public Task getNextTask(BlockingQueue<Task> queue) {
    boolean interrupted = false;
    try {
        while (true) {
            try {
                return queue.take();
            } catch (InterruptedException e) {
                interrupted = true;   // fall through and retry
            }
        }
    } finally {
        if (interrupted)
            Thread.currentThread().interrupt();
    }
}
```

Code with no blocking calls can poll the interrupted status. How often to poll is a trade-off between efficiency and responsiveness.

#### Example: Timed Run

Goal: run any `Runnable` for at most a given time.

**Attempt 1:** interrupt the calling thread later.

```java
// Don't do this
private static final ScheduledExecutorService cancelExec = ...;

public static void timedRun(Runnable r, long timeout, TimeUnit unit) {
    final Thread taskThread = Thread.currentThread();
    cancelExec.schedule(() -> taskThread.interrupt(), timeout, unit);
    r.run();
}
```

<details>
<summary>Why it fails</summary>

- `timedRun` doesn't know the caller's interruption policy.
- If the task finishes early, the interrupt may fire after `timedRun` has returned, hitting unrelated code.
- If the task ignores interruption, `timedRun` returns late or never.

</details>

**Attempt 2:** run the task in its own thread.

```java
public static void timedRun(final Runnable r, long timeout, TimeUnit unit)
        throws InterruptedException {
    class RethrowableTask implements Runnable {
        private volatile Throwable t;

        public void run() {
            try { r.run(); }
            catch (Throwable t) { this.t = t; }
        }

        void rethrow() {
            if (t != null)
                throw launderThrowable(t);
        }
    }

    RethrowableTask task = new RethrowableTask();
    final Thread taskThread = new Thread(task);
    taskThread.start();
    cancelExec.schedule(() -> taskThread.interrupt(), timeout, unit);
    taskThread.join(unit.toMillis(timeout));
    task.rethrow();
}
```

It returns on time and passes exceptions to the caller. The weakness: after a timed `join`, you can't tell whether the thread **finished** or the wait **timed out**.

#### Cancellation via `Future`

`Future.cancel(mayInterruptIfRunning)` returns whether the cancellation attempt succeeded, not whether the task noticed it.

| Argument | Effect                                               |
| -------- | ---------------------------------------------------- |
| `true`   | Interrupts the thread if the task is running         |
| `false`  | Only stops a task that hasn't started                |

Standard `Executor` threads have a policy that supports cancellation, so `cancel(true)` is safe with them. Never interrupt a pool thread directly: you don't know which task it is running.

```java
public static void timedRun(Runnable r, long timeout, TimeUnit unit)
        throws InterruptedException {
    Future<?> task = taskExec.submit(r);
    try {
        task.get(timeout, unit);
    } catch (TimeoutException e) {
        // task will be cancelled below
    } catch (ExecutionException e) {
        // exception thrown in task; rethrow
        throw launderThrowable(e.getCause());
    } finally {
        // harmless if the task already completed
        task.cancel(true);
    }
}
```

> When you no longer need a result, **cancel the task** with `Future.cancel`.

#### Non-interruptible Blocking

Some blocking operations ignore interruption; the interrupt only sets the status. Each needs its own way out.

| Blocked on                       | How to unblock                                                     |
| -------------------------------- | ------------------------------------------------------------------ |
| `java.io` socket `read`/`write`  | Close the socket; the thread gets `SocketException`                |
| `java.nio` `InterruptibleChannel` | Interrupt (`ClosedByInterruptException`) or close (`AsynchronousCloseException`); either closes the channel |
| `Selector.select`                | Call `wakeup` to make it return early, or `close` the selector     |
| Intrinsic lock                   | Not possible; use `Lock.lockInterruptibly()` instead               |

Override `interrupt` to hide the special handling:

```java
public class ReaderThread extends Thread {
    private final Socket socket;
    private final InputStream in;

    public ReaderThread(Socket socket) throws IOException {
        this.socket = socket;
        this.in = socket.getInputStream();
    }

    @Override
    public void interrupt() {
        try {
            socket.close();
        } catch (IOException ignored) {
        } finally {
            super.interrupt();
        }
    }

    public void run() {
        try {
            byte[] buf = new byte[BUFSZ];
            while (true) {
                int count = in.read(buf);
                if (count < 0)
                    break;
                else if (count > 0)
                    processBuffer(buf, count);
            }
        } catch (IOException e) { /* Allow thread to exit */ }
    }
}
```

#### Custom Cancellation with `newTaskFor`

The same idea works for tasks: since Java 6, override `newTaskFor` to return a `Future` with its own `cancel`. It can close sockets, log, or gather statistics.

```java
public interface CancellableTask<T> extends Callable<T> {
    void cancel();
    RunnableFuture<T> newTask();
}

@ThreadSafe
public class CancellingExecutor extends ThreadPoolExecutor {
    ...
    protected <T> RunnableFuture<T> newTaskFor(Callable<T> callable) {
        if (callable instanceof CancellableTask)
            return ((CancellableTask<T>) callable).newTask();
        else
            return super.newTaskFor(callable);
    }
}

public abstract class SocketUsingTask<T> implements CancellableTask<T> {
    @GuardedBy("this") private Socket socket;

    protected synchronized void setSocket(Socket s) { socket = s; }

    public synchronized void cancel() {
        try {
            if (socket != null)
                socket.close();
        } catch (IOException ignored) { }
    }

    public RunnableFuture<T> newTask() {
        return new FutureTask<T>(this) {
            public boolean cancel(boolean mayInterruptIfRunning) {
                try {
                    SocketUsingTask.this.cancel();
                } finally {
                    return super.cancel(mayInterruptIfRunning);
                }
            }
        };
    }
}
```

### Stopping a Thread-based Service

Services such as thread pools own threads and often outlive the method that created them.

- A thread should be interrupted or changed only by its **owner**, usually the class that created it.
- Ownership is **not transitive**: the application owns the service, the service owns the workers. The application shuts down the *service*, not the workers.

> **Provide lifecycle methods** whenever a thread-owning service outlives the method that created it.

#### Example: A Logging Service

Many threads produce log messages; one logger thread writes them.

```java
public class LogWriter {
    private final BlockingQueue<String> queue;
    private final LoggerThread logger;

    public LogWriter(Writer writer) {
        this.queue = new LinkedBlockingQueue<>(CAPACITY);
        this.logger = new LoggerThread(writer);
    }

    public void start() { logger.start(); }

    public void log(String msg) throws InterruptedException {
        queue.put(msg);
    }

    private class LoggerThread extends Thread {
        private final PrintWriter writer;
        ...
        public void run() {
            try {
                while (true)
                    writer.println(queue.take());
            } catch (InterruptedException ignored) {
            } finally {
                writer.close();
            }
        }
    }
}
```

Just interrupting the logger **loses queued messages** and can leave producers **blocked forever** in `log`.

Adding a flag is still unreliable, because it is **check-then-act**: a producer can pass the check just before shutdown and then block.

```java
// Unreliable
public void log(String msg) throws InterruptedException {
    if (!shutdownRequested)
        queue.put(msg);
    else
        throw new IllegalStateException("logger is shut down");
}
```

**Fix:** atomically check for shutdown and **reserve** the right to submit. The lock is not held during `put`, which may block.

```java
public class LogService {
    private final BlockingQueue<String> queue;
    private final LoggerThread loggerThread;
    private final PrintWriter writer;
    @GuardedBy("this") private boolean isShutdown;
    @GuardedBy("this") private int reservations;

    public void start() { loggerThread.start(); }

    public void stop() {
        synchronized (this) { isShutdown = true; }
        loggerThread.interrupt();
    }

    public void log(String msg) throws InterruptedException {
        synchronized (this) {
            if (isShutdown)
                throw new IllegalStateException("logger is shut down");
            ++reservations;
        }
        queue.put(msg);
    }

    private class LoggerThread extends Thread {
        public void run() {
            try {
                while (true) {
                    try {
                        synchronized (LogService.this) {
                            if (isShutdown && reservations == 0)
                                break;
                        }
                        String msg = queue.take();
                        synchronized (LogService.this) { --reservations; }
                        writer.println(msg);
                    } catch (InterruptedException e) { /* retry */ }
                }
            } finally {
                writer.close();
            }
        }
    }
}
```

*Note: the book's listing writes `synchronized (this)` inside `LoggerThread`, which locks the thread object. `LogService.this` is the lock that guards these fields.*

#### `ExecutorService` Shutdown

| Method          | Trade-off                                             |
| --------------- | ----------------------------------------------------- |
| `shutdown()`    | Slower but safer: all queued tasks are processed      |
| `shutdownNow()` | Faster but riskier: tasks may be interrupted midway   |

A service can wrap an executor, extending the ownership chain: application → service → executor → threads.

```java
public class LogService {
    private final ExecutorService exec = newSingleThreadExecutor();
    ...
    public void start() { }

    public void stop() throws InterruptedException {
        try {
            exec.shutdown();
            exec.awaitTermination(TIMEOUT, UNIT);
        } finally {
            writer.close();
        }
    }

    public void log(String msg) {
        try {
            exec.execute(new WriteTask(msg));
        } catch (RejectedExecutionException ignored) { }
    }
}
```

#### Poison Pills

A **poison pill** is a special queue item meaning "stop when you get this". With a FIFO queue, all earlier work is processed first. Producers must submit nothing after the pill.

```java
public class IndexingService {
    private static final File POISON = new File("");
    private final IndexerThread consumer = new IndexerThread();
    private final CrawlerThread producer = new CrawlerThread();
    private final BlockingQueue<File> queue;
    private final FileFilter fileFilter;
    private final File root;

    class CrawlerThread extends Thread {
        public void run() {
            try {
                crawl(root);
            } catch (InterruptedException e) { /* fall through */
            } finally {
                while (true) {
                    try {
                        queue.put(POISON);
                        break;
                    } catch (InterruptedException e1) { /* retry */ }
                }
            }
        }

        private void crawl(File root) throws InterruptedException { ... }
    }

    class IndexerThread extends Thread {
        public void run() {
            try {
                while (true) {
                    File file = queue.take();
                    if (file == POISON)
                        break;
                    else
                        indexFile(file);
                }
            } catch (InterruptedException consumed) { }
        }
    }

    public void start() {
        producer.start();
        consumer.start();
    }

    public void stop() { producer.interrupt(); }

    public void awaitTermination() throws InterruptedException {
        consumer.join();
    }
}
```

- Works only when the **number of producers and consumers is known**
- Many producers: the consumer stops after one pill per producer
- Many consumers: put one pill per consumer
- Reliable only with **unbounded queues**

#### One-shot Execution Service

If a method runs a batch of tasks and returns only when they finish, use a **private executor** that lives only as long as the call.

```java
boolean checkMail(Set<String> hosts, long timeout, TimeUnit unit)
        throws InterruptedException {
    ExecutorService exec = Executors.newCachedThreadPool();
    final AtomicBoolean hasNewMail = new AtomicBoolean(false);
    try {
        for (final String host : hosts)
            exec.execute(() -> {
                if (checkMail(host))
                    hasNewMail.set(true);
            });
    } finally {
        exec.shutdown();
        exec.awaitTermination(timeout, unit);
    }
    return hasNewMail.get();
}
```

#### Limitations of `shutdownNow`

`shutdownNow` returns tasks that **never started**, but not those that **started and didn't finish**. You can track these by wrapping the executor.

```java
public class TrackingExecutor extends AbstractExecutorService {
    private final ExecutorService exec;
    private final Set<Runnable> tasksCancelledAtShutdown =
            Collections.synchronizedSet(new HashSet<>());
    ...
    public List<Runnable> getCancelledTasks() {
        if (!exec.isTerminated())
            throw new IllegalStateException(...);
        return new ArrayList<>(tasksCancelledAtShutdown);
    }

    public void execute(final Runnable runnable) {
        exec.execute(() -> {
            try {
                runnable.run();
            } finally {
                if (isShutdown() && Thread.currentThread().isInterrupted())
                    tasksCancelledAtShutdown.add(runnable);
            }
        });
    }

    // delegate other ExecutorService methods to exec
}
```

A web crawler can use it to save unfinished pages and resume later:

```java
public abstract class WebCrawler {
    private volatile TrackingExecutor exec;
    @GuardedBy("this")
    private final Set<URL> urlsToCrawl = new HashSet<>();
    ...
    public synchronized void start() {
        exec = new TrackingExecutor(Executors.newCachedThreadPool());
        for (URL url : urlsToCrawl) submitCrawlTask(url);
        urlsToCrawl.clear();
    }

    public synchronized void stop() throws InterruptedException {
        try {
            saveUncrawled(exec.shutdownNow());
            if (exec.awaitTermination(TIMEOUT, UNIT))
                saveUncrawled(exec.getCancelledTasks());
        } finally {
            exec = null;
        }
    }

    protected abstract List<URL> processPage(URL url);

    private void saveUncrawled(List<Runnable> uncrawled) {
        for (Runnable task : uncrawled)
            urlsToCrawl.add(((CrawlTask) task).getPage());
    }

    private void submitCrawlTask(URL u) {
        exec.execute(new CrawlTask(u));
    }

    private class CrawlTask implements Runnable {
        private final URL url;
        ...
        public void run() {
            for (URL link : processPage(url)) {
                if (Thread.currentThread().isInterrupted())
                    return;
                submitCrawlTask(link);
            }
        }

        public URL getPage() { return url; }
    }
}
```

<details>
<summary>Details</summary>

- Tasks must preserve the interrupted status for tracking to work.
- There is an unavoidable race: a task may be recorded as cancelled although it completed. This is harmless if tasks are **idempotent** (running twice has the same effect as once).

</details>

### Abnormal Thread Termination

A failed thread in a concurrent program can go unnoticed while the application seems to keep working. This is **thread leakage**.

- The main cause is an uncaught `RuntimeException`.
- The damage varies: a pool of 49 instead of 50 may be fine; a dead GUI event thread freezes the application.

Threads that run **unknown code** (pool workers, the Swing event thread) should protect themselves with `try-catch` or `try-finally` and report the failure:

```java
public void run() {
    Throwable thrown = null;
    try {
        while (!isInterrupted())
            runTask(getTaskFromWorkQueue());
    } catch (Throwable e) {
        thrown = e;
    } finally {
        threadExited(this, thrown);   // pool may replace the worker
    }
}
```

#### Uncaught Exception Handlers

`UncaughtExceptionHandler` detects a thread dying from an uncaught exception. Without one, the stack trace goes to `System.err`.

```java
public class UEHLogger implements Thread.UncaughtExceptionHandler {
    public void uncaughtException(Thread t, Throwable e) {
        Logger logger = Logger.getAnonymousLogger();
        logger.log(Level.SEVERE,
                "Thread terminated with exception: " + t.getName(), e);
    }
}
```

> In long-running applications, give **every thread** a handler that at least logs the exception.

- For pool threads, set the handler through a `ThreadFactory`.
- To react to a task's failure, wrap the task or override `afterExecute` in `ThreadPoolExecutor`.

| Submitted with | Where an exception goes                                  |
| -------------- | -------------------------------------------------------- |
| `execute`      | The uncaught exception handler                           |
| `submit`       | Stored in the `Future`; `get` throws `ExecutionException` |

### JVM Shutdown

| Kind    | Triggered by                                                               |
| ------- | -------------------------------------------------------------------------- |
| Orderly | Last non-daemon thread ends, `System.exit`, `SIGINT` or Ctrl-C             |
| Abrupt  | `Runtime.halt`, or killing the process (`SIGKILL`); **hooks don't run**    |

```mermaid
flowchart LR
    A["Orderly shutdown begins"] --> B["Shutdown hooks run<br/>concurrently"] --> C["JVM halts"]
```

#### Shutdown Hooks

Hooks are unstarted threads registered with `Runtime.addShutdownHook`. They run in no guaranteed order, while application threads may still be running.

A hook should:

- Be thread-safe and avoid deadlock
- Assume nothing about application state
- Finish quickly

```java
public void start() {
    Runtime.getRuntime().addShutdownHook(new Thread() {
        public void run() {
            try { LogService.this.stop(); }
            catch (InterruptedException ignored) {}
        }
    });
}
```

Because hooks run concurrently, one may close a service another needs. Prefer **one hook** that runs all shutdown actions **sequentially, in dependency order**.

#### Daemon Threads

A **daemon thread** doesn't stop the JVM from exiting. New threads inherit the creator's daemon status, so threads started by `main` are normal by default.

When only daemon threads remain, the JVM shuts down and abandons them: no `finally` blocks, no stack unwinding.

- Good for housekeeping, such as expiring entries in an in-memory cache
- Dangerous for I/O or anything needing cleanup

> Daemon threads are no substitute for managing service lifecycles properly.

#### Finalizers

The garbage collector calls `finalize` to release resources such as files and sockets. Finalizers:

- Give no guarantee of **when or whether** they run
- Cost performance
- Need synchronization and are very hard to write correctly

Use `finally` blocks and explicit `close` methods instead. The exception is objects holding resources acquired by native methods.

> **Avoid finalizers.**

### Summary

- Java has no preemptive way to cancel tasks or stop threads
- **Interruption** is cooperative: you define the cancellation protocol and apply it consistently
- `FutureTask` and the `Executor` framework simplify cancellable tasks and services

---

*Note added beyond the book: `Thread.stop` no longer works as of Java 20; finalization has been deprecated for removal since Java 18; try-with-resources or `Cleaner` are the modern alternatives. Virtual threads are always daemon threads.*

## Applying Thread Pools

This chapter covers how to size, configure and extend thread pools, the hazards to watch for, and how to parallelize recursive algorithms.

### Tasks and Execution Policies

`Executor` decouples submission from execution, but **not completely**: some tasks only work with certain execution policies.

| Kind of task                 | Why the policy matters                                                  |
| ---------------------------- | ----------------------------------------------------------------------- |
| **Dependent** tasks          | Waiting on other tasks can cause liveness failures                      |
| **Thread-confined** tasks    | They assume a single thread; a larger pool breaks thread safety         |
| **Response-time-sensitive**  | Long tasks in a small pool delay visible feedback, as in a GUI          |
| Tasks using **`ThreadLocal`** | Pool threads are reused and replaced; values must not outlive the task |

Pools work best with **homogeneous, independent** tasks. Web, mail and file server requests usually qualify.

> Document any such requirement, so a later change of `Executor` doesn't undermine safety or liveness.

#### Thread Starvation Deadlock

If a pool task waits for another task that is stuck in the queue, and all threads are waiting like this, nothing can progress. In a single-threaded executor this always happens.

```java
// Don't do this
public class ThreadDeadlock {
    ExecutorService exec = Executors.newSingleThreadExecutor();

    public class RenderPageTask implements Callable<String> {
        public String call() throws Exception {
            Future<String> header, footer;
            header = exec.submit(new LoadFileTask("header.html"));
            footer = exec.submit(new LoadFileTask("footer.html"));
            String page = renderBody();
            // Will deadlock: task waits for results of its subtasks
            return header.get() + page + footer.get();
        }
    }
}
```

<details>
<summary>Details</summary>

- Larger pools can deadlock too, if every thread blocks on queued work.
- Tasks that wait for each other at a barrier can do the same.
- Pools have **hidden limits**: with 10 JDBC connections, a pool whose tasks each need one behaves like a pool of 10.

</details>

> When tasks are not independent, record the pool size and configuration constraints where the `Executor` is configured.

#### Long-running Tasks

Even without deadlock, long blocking tasks can clog a pool and slow down short ones.

**Mitigation:** use **timed waits** (`Thread.join`, `BlockingQueue.put`, `CountDownLatch.await`, `Selector.select`). On timeout, fail the task or requeue it, freeing the thread. A pool that is often full of blocked tasks may also be too small.

### Sizing Thread Pools

Don't hard-code the size; configure it or compute it from `availableProcessors`.

| Pool size     | Result                                                   |
| ------------- | -------------------------------------------------------- |
| **Too big**   | Contention for CPU and memory, possible exhaustion       |
| **Too small** | Idle processors while work waits                         |

- **Compute-bound tasks:** $N_{cpu} + 1$ threads. The extra one covers page faults and other pauses.
- **Tasks that block:** use more threads, based on the ratio of wait time to compute time:

$$
N_{threads} = N_{cpu} \times U_{cpu} \times \left(1 + \frac{W}{C}\right)
$$

where $U_{cpu}$ is the target CPU utilization (0 to 1) and $W/C$ is wait time over compute time.

*Example:* 8 CPUs, full utilization, 90 ms waiting per 10 ms computing: $8 \times 1 \times (1 + 9) = 80$ threads.

```java
int N_CPUS = Runtime.getRuntime().availableProcessors();
```

- Estimate $W/C$ by profiling, or benchmark several sizes.
- Other limits (memory, file and socket handles, connections): divide the total available by the amount each task needs. This gives an **upper bound**.
- Very different kinds of tasks deserve **separate pools**.

### Configuring `ThreadPoolExecutor`

It backs the pools returned by `Executors`. Its most general constructor:

```java
public ThreadPoolExecutor(int corePoolSize,
                          int maximumPoolSize,
                          long keepAliveTime,
                          TimeUnit unit,
                          BlockingQueue<Runnable> workQueue,
                          ThreadFactory threadFactory,
                          RejectedExecutionHandler handler) { ... }
```

#### Thread Creation and Teardown

| Setting               | Meaning                                                             |
| --------------------- | ------------------------------------------------------------------- |
| **Core pool size**    | Target size, kept even when idle                                    |
| **Maximum pool size** | Upper limit on pool threads                                         |
| **Keep-alive time**   | How long a thread above core size may stay idle before being removed |

```mermaid
flowchart TD
    A["Task submitted"] --> B{"Fewer than core<br/>threads?"}
    B -- yes --> C["Start a new thread"]
    B -- no --> D{"Queue accepts<br/>the task?"}
    D -- yes --> E["Task waits in queue"]
    D -- no --> F{"Fewer than maximum<br/>threads?"}
    F -- yes --> C
    F -- no --> G["Saturation policy"]
```

| Factory               | Core | Maximum             | Keep-alive             | Queue                 |
| --------------------- | ---- | ------------------- | ---------------------- | --------------------- |
| `newFixedThreadPool`  | n    | n                   | None (never times out) | `LinkedBlockingQueue` |
| `newCachedThreadPool` | 0    | `Integer.MAX_VALUE` | 1 minute               | `SynchronousQueue`    |

<details>
<summary>Details</summary>

- Core threads start as tasks arrive, unless you call `prestartAllCoreThreads`.
- A core size of zero with an ordinary queue behaves oddly: threads beyond the first appear only when the queue is full.
- Since Java 6, `allowCoreThreadTimeOut` lets core threads time out too.

</details>

#### Managing Queued Tasks

A fixed pool limits threads, but requests arriving too fast still pile up in the queue. Response times grow, and memory can run out.

| Queue                   | Examples                                                      | Behavior                                             |
| ----------------------- | ------------------------------------------------------------- | ---------------------------------------------------- |
| **Unbounded**           | `LinkedBlockingQueue` (default for fixed and single-thread)   | Can grow without limit                               |
| **Bounded**             | `ArrayBlockingQueue`, bounded `LinkedBlockingQueue`           | Protects resources; needs a saturation policy        |
| **Synchronous handoff** | `SynchronousQueue` (cached pool)                              | No queuing: hand to a thread, start one, or reject   |

- Tune queue size and pool size **together**. A large queue with a small pool saves memory and context switching, but may limit throughput.
- `SynchronousQueue` suits unbounded pools, or cases where rejecting excess tasks is acceptable.
- FIFO queues start tasks in arrival order; `PriorityBlockingQueue` orders them by priority. It is **unbounded**, despite the book listing it among bounded options.

> `newCachedThreadPool` is a good default. Use a fixed pool when you must limit concurrency, as in a server exposed to overload.

> Bounded pools or queues suit **independent** tasks only. For dependent tasks, use an unbounded pool.

#### Saturation Policies

Used when a bounded queue is full (and the pool is at maximum), or after shutdown. Set with `setRejectedExecutionHandler`.

| Policy                  | Behavior                                                                |
| ----------------------- | ----------------------------------------------------------------------- |
| `AbortPolicy` (default) | `execute` throws `RejectedExecutionException`                           |
| `DiscardPolicy`         | Silently drops the new task                                             |
| `DiscardOldestPolicy`   | Drops the next task in line, then retries (bad with a priority queue)   |
| `CallerRunsPolicy`      | The submitting thread runs the task, which **throttles** submission     |

```java
ThreadPoolExecutor executor
    = new ThreadPoolExecutor(N_THREADS, N_THREADS,
        0L, TimeUnit.MILLISECONDS,
        new LinkedBlockingQueue<Runnable>(CAPACITY));
executor.setRejectedExecutionHandler(
    new ThreadPoolExecutor.CallerRunsPolicy());
```

<details>
<summary>How caller-runs degrades gracefully</summary>

In a web server, the main thread runs the overflow task, so for a while it neither submits nor calls `accept`. Requests back up in the TCP layer instead. Overload moves outward: pool → queue → application → TCP → client.

</details>

No built-in policy makes `execute` **block**. Use a `Semaphore` with an unbounded queue; set the bound to pool size plus the queued tasks you allow.

```java
@ThreadSafe
public class BoundedExecutor {
    private final Executor exec;
    private final Semaphore semaphore;

    public BoundedExecutor(Executor exec, int bound) {
        this.exec = exec;
        this.semaphore = new Semaphore(bound);
    }

    public void submitTask(final Runnable command)
            throws InterruptedException {
        semaphore.acquire();
        try {
            exec.execute(() -> {
                try {
                    command.run();
                } finally {
                    semaphore.release();
                }
            });
        } catch (RejectedExecutionException e) {
            semaphore.release();
        }
    }
}
```

#### Thread Factories

The pool creates every thread through a `ThreadFactory`. The default makes non-daemon threads with no special configuration.

```java
public interface ThreadFactory {
    Thread newThread(Runnable r);
}
```

Use a custom factory to give threads meaningful names, set an `UncaughtExceptionHandler`, or add logging. Changing priority or daemon status is rarely a good idea.

```java
public class MyThreadFactory implements ThreadFactory {
    private final String poolName;

    public MyThreadFactory(String poolName) {
        this.poolName = poolName;
    }

    public Thread newThread(Runnable runnable) {
        return new MyAppThread(runnable, poolName);
    }
}
```

```java
public class MyAppThread extends Thread {
    public static final String DEFAULT_NAME = "MyAppThread";
    private static volatile boolean debugLifecycle = false;
    private static final AtomicInteger created = new AtomicInteger();
    private static final AtomicInteger alive = new AtomicInteger();
    private static final Logger log = Logger.getAnonymousLogger();

    public MyAppThread(Runnable r) { this(r, DEFAULT_NAME); }

    public MyAppThread(Runnable runnable, String name) {
        super(runnable, name + "-" + created.incrementAndGet());
        setUncaughtExceptionHandler((t, e) ->
                log.log(Level.SEVERE,
                        "UNCAUGHT in thread " + t.getName(), e));
    }

    @Override
    public void run() {
        // Copy debug flag to keep a consistent value throughout
        boolean debug = debugLifecycle;
        if (debug) log.log(Level.FINE, "Created " + getName());
        try {
            alive.incrementAndGet();
            super.run();
        } finally {
            alive.decrementAndGet();
            if (debug) log.log(Level.FINE, "Exiting " + getName());
        }
    }

    public static int getThreadsCreated() { return created.get(); }
    public static int getThreadsAlive() { return alive.get(); }
    public static boolean getDebug() { return debugLifecycle; }
    public static void setDebug(boolean b) { debugLifecycle = b; }
}
```

#### Changing Settings After Construction

Most constructor settings also have setters.

```java
ExecutorService exec = Executors.newCachedThreadPool();
if (exec instanceof ThreadPoolExecutor)
    ((ThreadPoolExecutor) exec).setCorePoolSize(10);
else
    throw new AssertionError("Oops, bad assumption");
```

To stop others changing the policy, wrap the executor with `Executors.unconfigurableExecutorService`. `newSingleThreadExecutor` is already wrapped this way, so nobody can enlarge it and break its no-concurrency promise.

### Extending `ThreadPoolExecutor`

| Hook            | When it runs                             | Notes                                                        |
| --------------- | ---------------------------------------- | ------------------------------------------------------------ |
| `beforeExecute` | In the worker, before each task          | If it throws a `RuntimeException`, the task is skipped       |
| `afterExecute`  | In the worker, after each task           | Runs after normal return or a thrown exception or error      |
| `terminated`    | Once, after shutdown is complete         | Release resources, log final statistics                      |

*Note: the book says `afterExecute` is skipped when a task ends with an `Error`. Current JDKs do call it.*

**Example:** timing every task. A `ThreadLocal` carries the start time, since both hooks run in the same thread.

```java
public class TimingThreadPool extends ThreadPoolExecutor {
    private final ThreadLocal<Long> startTime = new ThreadLocal<>();
    private final Logger log = Logger.getLogger("TimingThreadPool");
    private final AtomicLong numTasks = new AtomicLong();
    private final AtomicLong totalTime = new AtomicLong();
    ...

    protected void beforeExecute(Thread t, Runnable r) {
        super.beforeExecute(t, r);
        log.fine(String.format("Thread %s: start %s", t, r));
        startTime.set(System.nanoTime());
    }

    protected void afterExecute(Runnable r, Throwable t) {
        try {
            long taskTime = System.nanoTime() - startTime.get();
            numTasks.incrementAndGet();
            totalTime.addAndGet(taskTime);
            log.fine(String.format("Thread %s: end %s, time=%dns",
                    Thread.currentThread(), r, taskTime));
        } finally {
            super.afterExecute(r, t);
        }
    }

    protected void terminated() {
        try {
            long n = numTasks.get();
            if (n > 0)
                log.info(String.format("Terminated: avg time=%dns",
                        totalTime.get() / n));
        } finally {
            super.terminated();
        }
    }
}
```

### Parallelizing Recursive Algorithms

#### Loops

Independent loop iterations can each become a task.

```java
void processSequentially(List<Element> elements) {
    for (Element e : elements)
        process(e);
}

void processInParallel(Executor exec, List<Element> elements) {
    for (final Element e : elements)
        exec.execute(() -> process(e));
}
```

`processInParallel` returns once the tasks are **queued**. To wait for them, use `invokeAll`; to take results as they finish, use a `CompletionService`.

> Parallelize a loop when iterations are **independent** and each does enough work to repay the cost of a task.

#### Tree Recursion

The traversal stays sequential; only the computations run in parallel.

```java
public <T> void sequentialRecursive(List<Node<T>> nodes,
                                    Collection<T> results) {
    for (Node<T> n : nodes) {
        results.add(n.compute());
        sequentialRecursive(n.getChildren(), results);
    }
}

public <T> void parallelRecursive(final Executor exec,
                                  List<Node<T>> nodes,
                                  final Collection<T> results) {
    for (final Node<T> n : nodes) {
        exec.execute(() -> results.add(n.compute()));
        parallelRecursive(exec, n.getChildren(), results);
    }
}
```

`results` must be thread-safe. To wait for all of them, use a private executor:

```java
public <T> Collection<T> getParallelResults(List<Node<T>> nodes)
        throws InterruptedException {
    ExecutorService exec = Executors.newCachedThreadPool();
    Queue<T> resultQueue = new ConcurrentLinkedQueue<>();
    parallelRecursive(exec, nodes, resultQueue);
    exec.shutdown();
    exec.awaitTermination(Long.MAX_VALUE, TimeUnit.SECONDS);
    return resultQueue;
}
```

### Example: A Puzzle Solver

Find a sequence of moves from a start position to a goal, as in sliding-block puzzles.

```java
public interface Puzzle<P, M> {
    P initialPosition();
    boolean isGoal(P position);
    Set<M> legalMoves(P position);
    P move(P position, M move);
}
```

Each `Node` links back to the previous one, so the move list can be rebuilt.

```java
@Immutable
static class Node<P, M> {
    final P pos;
    final M move;
    final Node<P, M> prev;

    Node(P pos, M move, Node<P, M> prev) { ... }

    List<M> asMoveList() {
        List<M> solution = new LinkedList<>();
        for (Node<P, M> n = this; n.move != null; n = n.prev)
            solution.add(0, n.move);
        return solution;
    }
}
```

#### Sequential Solver

A depth-first search that remembers visited positions.

```java
public class SequentialPuzzleSolver<P, M> {
    private final Puzzle<P, M> puzzle;
    private final Set<P> seen = new HashSet<>();

    public SequentialPuzzleSolver(Puzzle<P, M> puzzle) {
        this.puzzle = puzzle;
    }

    public List<M> solve() {
        P pos = puzzle.initialPosition();
        return search(new Node<P, M>(pos, null, null));
    }

    private List<M> search(Node<P, M> node) {
        if (!seen.contains(node.pos)) {
            seen.add(node.pos);
            if (puzzle.isGoal(node.pos))
                return node.asMoveList();
            for (M move : puzzle.legalMoves(node.pos)) {
                P pos = puzzle.move(node.pos, move);
                Node<P, M> child = new Node<>(pos, move, node);
                List<M> result = search(child);
                if (result != null)
                    return result;
            }
        }
        return null;
    }
}
```

#### Concurrent Solver

```java
public class ConcurrentPuzzleSolver<P, M> {
    private final Puzzle<P, M> puzzle;
    private final ExecutorService exec;
    private final ConcurrentMap<P, Boolean> seen;
    final ValueLatch<Node<P, M>> solution = new ValueLatch<>();
    ...

    public List<M> solve() throws InterruptedException {
        try {
            P p = puzzle.initialPosition();
            exec.execute(newTask(p, null, null));
            // block until solution found
            Node<P, M> solnNode = solution.getValue();
            return (solnNode == null) ? null : solnNode.asMoveList();
        } finally {
            exec.shutdown();
        }
    }

    protected Runnable newTask(P p, M m, Node<P, M> n) {
        return new SolverTask(p, m, n);
    }

    class SolverTask extends Node<P, M> implements Runnable {
        ...
        public void run() {
            if (solution.isSet()
                    || seen.putIfAbsent(pos, true) != null)
                return;   // already solved, or position already seen
            if (puzzle.isGoal(pos))
                solution.setValue(this);
            else
                for (M m : puzzle.legalMoves(pos))
                    exec.execute(newTask(puzzle.move(pos, m), m, this));
        }
    }
}
```

A **result-bearing latch** keeps only the first solution:

```java
@ThreadSafe
public class ValueLatch<T> {
    @GuardedBy("this") private T value = null;
    private final CountDownLatch done = new CountDownLatch(1);

    public boolean isSet() {
        return done.getCount() == 0;
    }

    public synchronized void setValue(T newValue) {
        if (!isSet()) {
            value = newValue;
            done.countDown();
        }
    }

    public T getValue() throws InterruptedException {
        done.await();
        synchronized (this) {
            return value;
        }
    }
}
```

<details>
<summary>Design notes</summary>

- `putIfAbsent` checks and records a position **atomically**.
- The pool's work queue holds the search state instead of the call stack. The search is roughly **breadth-first**, so it avoids stack overflow but can still run out of memory.
- After `shutdown`, tasks still running may submit more. Set the rejection handler to **discard** them.

</details>

#### Detecting No Solution

The solver above waits **forever** if there is no solution. Count the active tasks, and set `null` when the count reaches zero.

```java
public class PuzzleSolver<P, M> extends ConcurrentPuzzleSolver<P, M> {
    ...
    private final AtomicInteger taskCount = new AtomicInteger(0);

    protected Runnable newTask(P p, M m, Node<P, M> n) {
        return new CountingSolverTask(p, m, n);
    }

    class CountingSolverTask extends SolverTask {
        CountingSolverTask(P pos, M move, Node<P, M> prev) {
            super(pos, move, prev);
            taskCount.incrementAndGet();
        }

        public void run() {
            try {
                super.run();
            } finally {
                if (taskCount.decrementAndGet() == 0)
                    solution.setValue(null);
            }
        }
    }
}
```

Other ways to stop: a time limit (a timed `getValue`), a cap on positions searched, or cancellation by the client.

### Summary

- Some tasks **require** or **rule out** certain execution policies
- Size pools from CPU count, wait-to-compute ratio and other resource limits
- Choose pool size, queue and saturation policy together
- `ThreadFactory` and execution hooks add naming, logging and statistics
- Independent loop and recursive work can run in parallel

---

*Note added beyond the book: Java 7 added the fork/join framework, often a better fit for recursive parallelism. Virtual threads (Java 21) should not be pooled; use `Executors.newVirtualThreadPerTaskExecutor()` and limit scarce resources with a `Semaphore`. `privilegedThreadFactory` has been deprecated for removal since Java 17.*

## Testing Concurrent Programs

Concurrent programs are **non-deterministic**, so failures may be rare and hard to reproduce. Tests must be more extensive and run longer than sequential tests.

| Test kind       | Checks                              | Challenge                                                   |
| --------------- | ----------------------------------- | ----------------------------------------------------------- |
| **Safety**      | Nothing bad happens (invariants)    | The check itself can race, or hide the bug                  |
| **Liveness**    | Something good eventually happens   | Is it blocked, or just slow? How long should you wait?      |
| **Performance** | Good things happen quickly enough   | Measurements are easy to distort                            |

Performance is measured as:

- **Throughput:** rate at which tasks complete
- **Responsiveness (latency):** delay from request to completion
- **Scalability:** how throughput improves with more resources, usually CPUs

> Test code can change timing and mask bugs. Bugs that vanish when you add test code are called **Heisenbugs**.

### Testing for Correctness

Start as for a sequential class: find the **invariants** and **post-conditions** you can check mechanically. The running example is a bounded buffer controlled by two semaphores.

```java
@ThreadSafe
public class BoundedBuffer<E> {
    private final Semaphore availableItems, availableSpaces;
    @GuardedBy("this") private final E[] items;
    @GuardedBy("this") private int putPosition = 0, takePosition = 0;

    @SuppressWarnings("unchecked")
    public BoundedBuffer(int capacity) {
        availableItems = new Semaphore(0);
        availableSpaces = new Semaphore(capacity);
        items = (E[]) new Object[capacity];
    }

    public boolean isEmpty() {
        return availableItems.availablePermits() == 0;
    }

    public boolean isFull() {
        return availableSpaces.availablePermits() == 0;
    }

    public void put(E x) throws InterruptedException {
        availableSpaces.acquire();
        doInsert(x);
        availableItems.release();
    }

    public E take() throws InterruptedException {
        availableItems.acquire();
        E item = doExtract();
        availableSpaces.release();
        return item;
    }

    private synchronized void doInsert(E x) {
        int i = putPosition;
        items[i] = x;
        putPosition = (++i == items.length) ? 0 : i;
    }

    private synchronized E doExtract() {
        int i = takePosition;
        E x = items[i];
        items[i] = null;
        takePosition = (++i == items.length) ? 0 : i;
        return x;
    }
}
```

*In real code, use `ArrayBlockingQueue` or `LinkedBlockingQueue`.*

#### Basic Unit Tests

Run sequential tests first. They reveal problems that have nothing to do with concurrency.

```java
class BoundedBufferTest extends TestCase {
    void testIsEmptyWhenConstructed() {
        BoundedBuffer<Integer> bb = new BoundedBuffer<>(10);
        assertTrue(bb.isEmpty());
        assertFalse(bb.isFull());
    }

    void testIsFullAfterPuts() throws InterruptedException {
        BoundedBuffer<Integer> bb = new BoundedBuffer<>(10);
        for (int i = 0; i < 10; i++)
            bb.put(i);
        assertTrue(bb.isFull());
        assertFalse(bb.isEmpty());
    }
}
```

#### Testing Blocking Operations

A test of a blocking method succeeds only if the thread **does not proceed**:

1. Start the blocking call in another thread
2. Wait long enough for it to block
3. Interrupt it
4. `join` with a timeout and check that the thread has ended

```java
void testTakeBlocksWhenEmpty() {
    final BoundedBuffer<Integer> bb = new BoundedBuffer<>(10);
    final AtomicBoolean returned = new AtomicBoolean(false);
    Thread taker = new Thread() {
        public void run() {
            try {
                bb.take();
                returned.set(true);   // getting here is an error
            } catch (InterruptedException success) { }
        }
    };
    try {
        taker.start();
        Thread.sleep(LOCKUP_DETECT_TIMEOUT);
        taker.interrupt();
        taker.join(LOCKUP_DETECT_TIMEOUT);
        assertFalse(taker.isAlive());
        assertFalse(returned.get());
    } catch (Exception unexpected) {
        fail();
    }
}
```

*Note: the book calls `fail()` inside the taker thread. That doesn't fail the test, because the error stays in that thread, so this version records a flag and checks it in the test thread.*

- Test frameworks don't track helper threads; **pass failures back** to the test thread.
- Don't rely on `Thread.getState` to confirm blocking. A blocked thread need not be in a waiting state. Use it only for debugging.

#### Testing Safety

The tests above won't find data races. For that, many threads must `put` and `take` at once.

> Find properties that are **easy to check**, likely to fail if something is wrong, and that need **no extra synchronization**.

For producer-consumer classes, verify that everything put in comes out, and nothing else:

| Scenario                    | Checksum to use                                  |
| --------------------------- | ------------------------------------------------ |
| One producer, one consumer  | Order-**sensitive**, so order is checked too     |
| Many producers or consumers | Order-**insensitive** (addition or XOR)          |

Test data should be **unguessable**, or the compiler may precompute results. Shared random number generators add synchronization, so give each thread a cheap one:

```java
static int xorShift(int y) {
    y ^= (y << 6);
    y ^= (y >>> 21);
    y ^= (y << 7);
    return y;
}
```

The producer-consumer test:

```java
public class PutTakeTest {
    private static final ExecutorService pool
            = Executors.newCachedThreadPool();
    private final AtomicInteger putSum = new AtomicInteger(0);
    private final AtomicInteger takeSum = new AtomicInteger(0);
    private final CyclicBarrier barrier;
    private final BoundedBuffer<Integer> bb;
    private final int nTrials, nPairs;

    public static void main(String[] args) {
        new PutTakeTest(10, 10, 100000).test();   // sample parameters
        pool.shutdown();
    }

    PutTakeTest(int capacity, int npairs, int ntrials) {
        this.bb = new BoundedBuffer<>(capacity);
        this.nTrials = ntrials;
        this.nPairs = npairs;
        this.barrier = new CyclicBarrier(npairs * 2 + 1);
    }

    void test() {
        try {
            for (int i = 0; i < nPairs; i++) {
                pool.execute(new Producer());
                pool.execute(new Consumer());
            }
            barrier.await();   // wait for all threads to be ready
            barrier.await();   // wait for all threads to finish
            assertEquals(putSum.get(), takeSum.get());
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    class Producer implements Runnable {
        public void run() {
            try {
                int seed = (this.hashCode() ^ (int) System.nanoTime());
                int sum = 0;
                barrier.await();
                for (int i = nTrials; i > 0; --i) {
                    bb.put(seed);
                    sum += seed;
                    seed = xorShift(seed);
                }
                putSum.getAndAdd(sum);
                barrier.await();
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        }
    }

    class Consumer implements Runnable {
        public void run() {
            try {
                barrier.await();
                int sum = 0;
                for (int i = nTrials; i > 0; --i) {
                    sum += bb.take();
                }
                takeSum.getAndAdd(sum);
                barrier.await();
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        }
    }
}
```

<details>
<summary>Techniques used</summary>

- **Per-thread checksums**, combined at the end, to avoid added contention.
- A **`CyclicBarrier`** so all threads are running before work starts. Otherwise early threads may finish before later ones begin.
- **Deterministic termination:** equal numbers of producers and consumers, each handling the same number of items.
- Such tests quickly catch errors such as `doInsert` and `doExtract` not being `synchronized`.
- A bug may stop the test from ever finishing, so set a **test timeout**.

</details>

> Run on **multiprocessor** systems with **more active threads than CPUs**, to get less predictable interleavings.

#### Testing Resource Management

A class should also not **leak** memory, threads, handles or connections. For a bounded buffer, preventing exhaustion is the whole point.

Take a heap snapshot, fill and empty the buffer, then compare:

```java
class Big { double[] data = new double[100000]; }

void testLeak() throws InterruptedException {
    BoundedBuffer<Big> bb = new BoundedBuffer<>(CAPACITY);
    int heapSize1 = /* snapshot heap */ ;
    for (int i = 0; i < CAPACITY; i++)
        bb.put(new Big());
    for (int i = 0; i < CAPACITY; i++)
        bb.take();
    int heapSize2 = /* snapshot heap */ ;
    assertTrue(Math.abs(heapSize1 - heapSize2) < THRESHOLD);
}
```

If `doExtract` didn't set `items[i] = null`, the second snapshot would be much larger.

#### Using Callbacks

Callbacks into your code are good places to check invariants. A `ThreadFactory` can count the threads a pool creates:

```java
class TestingThreadFactory implements ThreadFactory {
    public final AtomicInteger numCreated = new AtomicInteger();
    private final ThreadFactory factory
            = Executors.defaultThreadFactory();

    public Thread newThread(Runnable r) {
        numCreated.incrementAndGet();
        return factory.newThread(r);
    }
}
```

Long-running tasks keep the pool busy long enough to check that it expands:

```java
public void testPoolExpansion() throws InterruptedException {
    int MAX_SIZE = 10;
    ExecutorService exec =
            Executors.newFixedThreadPool(MAX_SIZE, threadFactory);

    for (int i = 0; i < 10 * MAX_SIZE; i++)
        exec.execute(() -> {
            try {
                Thread.sleep(Long.MAX_VALUE);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });
    for (int i = 0;
         i < 20 && threadFactory.numCreated.get() < MAX_SIZE;
         i++)
        Thread.sleep(100);
    assertEquals(MAX_SIZE, threadFactory.numCreated.get());
    exec.shutdownNow();
}
```

*Note: here `threadFactory` is a `TestingThreadFactory` field. The book's listing doesn't pass it to the pool, so its count would stay at zero.*

#### Generating More Interleavings

- Test on systems with different CPU counts, operating systems and processor architectures.
- Call `Thread.yield` in the middle of operations on shared state, to encourage context switches. The JVM may ignore it; a short sleep is slower but more reliable.

```java
public synchronized void transferCredits(Account from, Account to,
                                         int amount) {
    from.setBalance(from.getBalance() - amount);
    if (random.nextInt(1000) > THRESHOLD)
        Thread.yield();   // invariant is broken at this point
    to.setBalance(to.getBalance() + amount);
}
```

### Testing for Performance

Performance tests measure **realistic usage scenarios**. Include some correctness checks, so you don't measure broken code. They also help choose sizes, such as thread counts and buffer capacities.

#### Adding Timing

Time the whole run and divide by the number of operations. A **barrier action** records the start and end.

```java
public class BarrierTimer implements Runnable {
    private boolean started;
    private long startTime, endTime;

    public synchronized void run() {
        long t = System.nanoTime();
        if (!started) {
            started = true;
            startTime = t;
        } else
            endTime = t;
    }

    public synchronized void clear() {
        started = false;
    }

    public synchronized long getTime() {
        return endTime - startTime;
    }
}
```

`TimedPutTakeTest` is `PutTakeTest` with this timer:

```java
// in the constructor
this.timer = new BarrierTimer();
this.barrier = new CyclicBarrier(npairs * 2 + 1, timer);

public void test() {
    try {
        timer.clear();
        for (int i = 0; i < nPairs; i++) {
            pool.execute(new Producer());
            pool.execute(new Consumer());
        }
        barrier.await();
        barrier.await();
        long nsPerItem = timer.getTime() / (nPairs * (long) nTrials);
        System.out.print("Throughput: " + nsPerItem + " ns/item");
        assertEquals(putSum.get(), takeSum.get());
    } catch (Exception e) {
        throw new RuntimeException(e);
    }
}
```

The driver tries several capacities and thread counts, running each twice:

```java
public static void main(String[] args) throws Exception {
    int tpt = 100000;   // trials per thread
    for (int cap = 1; cap <= 1000; cap *= 10) {
        System.out.println("Capacity: " + cap);
        for (int pairs = 1; pairs <= 128; pairs *= 2) {
            TimedPutTakeTest t = new TimedPutTakeTest(cap, pairs, tpt);
            System.out.print("Pairs: " + pairs + "\t");
            t.test();
            System.out.print("\t");
            Thread.sleep(1000);
            t.test();
            System.out.println();
            Thread.sleep(1000);
        }
    }
    pool.shutdown();
}
```

Findings on the authors' 4-way machine:

- A capacity of **1** gives very poor throughput, since threads block constantly.
- A capacity of **10** is far better; larger sizes give diminishing returns.
- Many more threads hurt only slightly here, because the threads do almost no real work. Don't assume this for a real application.

#### Comparing Algorithms

`BoundedBuffer` is much slower than the library queues, because each operation has several points of contention.

| Implementation        | Observed in the book's test (256 elements)                          |
| --------------------- | ------------------------------------------------------------------- |
| `LinkedBlockingQueue` | Scales best: head and tail are updated independently                |
| `ArrayBlockingQueue`  | In between                                                          |
| `BoundedBuffer`       | Slowest                                                             |

> Allocating more can still **scale better** if it reduces contention.

#### Measuring Responsiveness

Sometimes **variance** matters more than the average: "what share of operations finish within 100 ms?" Plot a **histogram** of completion times. Time small batches, since a single operation may be shorter than the timer can resolve.

| Semaphores (buffer of 1000) | Throughput  | Variance                        |
| --------------------------- | ----------- | ------------------------------- |
| Non-fair (default)          | Much higher | High: 104 to 8,714 ms           |
| Fair                        | Much lower  | Low: 38,194 to 38,207 ms        |

With a buffer of 1, threads block constantly anyway, so fair and non-fair perform about the same.

### Performance Testing Pitfalls

| Pitfall                   | Problem                                                    | Remedy                                                                 |
| ------------------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------- |
| **Garbage collection**    | A collection may or may not fall inside the measured run   | Run long enough to include many collections (check with `-verbose:gc`) |
| **Dynamic compilation**   | Timing mixes interpreting, compiling and compiled code     | Warm up first, or run for minutes (check with `-XX:+PrintCompilation`) |
| **Unrealistic code paths** | The JIT optimizes for what the test does                  | Cover realistic paths; mix in multithreaded use                        |
| **Unrealistic contention** | Too much or too little changes the results                | Include realistic thread-local work                                    |
| **Dead code elimination** | The compiler removes work whose result is unused           | Use every result, and make inputs unguessable                          |

- Repeat runs in one JVM, discard the first group, and investigate if the rest disagree.
- Pause between **unrelated** trials so JVM background work can finish.

A cheap way to "use" a result without real I/O:

```java
if (foo.x.hashCode() == System.nanoTime())
    System.out.print(" ");
```

### Complementary Approaches

Testing can't find every bug. The goal is **confidence**, so combine methods.

#### Code Review

Have someone other than the author review concurrent code. Experts often spot races that tests miss. Review also improves comments. It doesn't replace testing.

#### Static Analysis

Tools such as FindBugs find known bug patterns without running the code. Their warnings need human judgment.

| Bug pattern                     | Problem                                                  |
| ------------------------------- | -------------------------------------------------------- |
| Inconsistent synchronization    | A field is not always accessed with its lock             |
| Calling `Thread.run`            | Usually `start` was meant                                |
| Unreleased lock                 | Missing `unlock` in `finally`                            |
| Empty `synchronized` block      | Usually a misunderstanding                               |
| Double-checked locking          | Broken without `volatile`                                |
| Starting a thread in a constructor | `this` can escape                                     |
| Notification errors             | `notify` without any state change                        |
| Condition wait errors           | `wait`/`await` without the lock, a loop or a predicate   |
| Misuse of `Lock` or `Condition` | `synchronized(lock)`, or `wait` instead of `await`       |
| Sleeping or waiting with a lock | Blocks other threads                                     |
| Spin loops                      | Waste CPU; may never end if the field isn't `volatile`   |

#### Aspect-oriented Techniques

Of limited use for concurrency, but aspects can assert rules such as "Swing methods run only on the event thread".

#### Profilers and Monitoring

Profilers show a timeline of thread states and CPU use, though they disturb timing. Through JMX, `ThreadInfo` shows what a thread is blocked on and, with contention monitoring enabled, how often and how long it has waited.

### Summary

- Concurrency failures are **rare and timing-dependent**, and test code can hide them
- Test safety with many threads and cheap, order-insensitive checksums
- Benchmarks are distorted by garbage collection, compilation and optimization
- Combine tests, code review and static analysis

---

*Note added beyond the book: use JMH for benchmarks and jcstress for concurrency stress tests. SpotBugs is the successor to FindBugs. Double-checked locking is correct since Java 5 if the field is `volatile`.*

