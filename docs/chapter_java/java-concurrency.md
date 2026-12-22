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

This page is a template for a section. Prose, math, and code live in one
Markdown file. The code cells below run on every build.

## Concurrency basics

### Non-thread-safe code

```java
public class Counter {
    private int count = 0;

    public void increment() {
        count++;
    }

    public int getCount() {
        return count;
    }
}
```

![Non-thread-safe](image/threadsafe_nonthreadsafe.png)

### Thread-safe code

```java
public class SafeCounter {
    private int count = 0;

    public synchronized void increment() {
        count++;
    }

    public synchronized int getCount() {
        return count;
    }
}
```

Thread safety means code behaves correctly when multiple threads run it at the same time, with no corrupted data, lost updates, or unpredictable results, regardless of how the threads' execution interleaves.

```java
public class StatelessFactorizer implements Servlet {
    public void service(ServletRequest req, Servletresponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        encodeIntoresponse(resp, factors);
    }
}
```

Stateless objects are always thread-safe. They do not have any mutable state that can be corrupted by concurrent access.

### Atomicity

Atomicity means an operation either completes entirely or doesn't happen at all, and no other thread or process can see it half-done.

```java
public class UnsafeCountingFactorizer implements Servlet {
    private long count = 0;

    public long getCount() {
        return count;
    }

    public void service(ServletRequest req, Servletresponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        count++;
        encodeIntoresponse(resp, factors);
    }
}
```

In concurrency, count++ is not atomic because it's three steps (read, add, write), and another thread can slip in between them. An atomic operation executes as a single, uninterruptible unit.

### Race conditions

A race condition occurs when the correctness of a computation depends on the relative timing or interleaving of multiple threads by the runtime; in other words, when getting the right answer relies on lucky timing. The most common type of race condition is check-then-act, where a potentially stale observation is used to make a decision on what to do next.

Example: Two threads read the same value of a variable, then both increment it and write it back. The final value is only correct if one thread happens to run before the other.

### Race conditions in Lazy Initialization

```java
public class LazyInit {
    private ExpensiveObject instance;

    public ExpensiveObject getInstance() {
        if (instance == null) {
            instance = new ExpensiveObject(); // This is a race condition
        }
        return instance;
    }
}
```

<details>
<summary>Details</summary>
LazyInit has race conditions that can undermine its correctness. Say that threads A and B execute getInstance at the same time. A sees that instance is null, and instantiates a new ExpensiveObject. B also checks if instance is null. Whether instance is null at this point depends unpredictably on timing, including the vagaries of scheduling and how long A takes to instantiate the ExpensiveObject and set the instance field. If instance is null when B examines it, the two callers to getInstance may receive two different results, even though getInstance is always supposed to return the same instance.
<br>
<br>
Like most concurrency errors, race conditions don't always result in failure: some unlucky timing is also required. But race conditions can cause serious problems. If LazyInit is used to instantiate an application-wide registry, having it return different instances from multiple invocations could cause registrations to be lost or multiple activities to have inconsistent views of the set of registered objects.
</details>
<br>
To fix the <code>UnsafeCountingFactorizer</code>, we can make the count variable an <code>AtomicLong</code>, which provides atomic operations for incrementing and getting the value.

```java
import java.util.concurrent.atomic.AtomicLong;

public class SafeCountingFactorizer implements Servlet {
    private final AtomicLong count = new AtomicLong(0);

    public long getCount() {
        return count.get();
    }

    public void service(ServletRequest req, ServletResponse resp) {
        BigInteger i = extractFromRequest(req);
        BigInteger[] factors = factor(i);
        count.incrementAndGet();
        encodeIntoResponse(resp, factors);
    }
}
```

### Intrinsic lock

Java provides a built‐in locking mechanism for enforcing atomicity: the <code>synchronized</code> block.
A <code>synchronized</code> block has two parts:

1. A **reference to an object** that will serve as the lock
2. A **block of code** to be guarded by that lock.

A <code>synchronized</code> method is shorthand for a <code>synchronized</code> block that spans an entire method
body, and whose lock is the object on which the method is being invoked. (Static synchronized methods use the Class
object for the lock.)

```java
synchronized (lock) {
    // Access or modify shared state guarded by lock
}
```

<details>
<summary>Details</summary>
Every Java object can implicitly act as a lock for purposes of synchronization; these built‐in locks are called intrinsic locks
or monitor locks. The lock is automatically acquired by the executing thread before entering a <code>synchronized</code> block and
automatically released when control exits the <code>synchronized</code> block, whether by the normal control path or by throwing
an exception out of the block. The only way to acquire an intrinsic lock is to enter a <code>synchronized</code> block or method
guarded by that lock.
<br>
<br>
Intrinsic locks in Java act as mutexes (or mutual exclusion locks), which means that at most one thread may own the
lock. When thread A attempts to acquire a lock held by thread B, A must wait, or block, until B releases it. If B never
releases the lock, A waits forever.
<br>
<br>
Since only one thread at a time can execute a block of code guarded by a given lock, the <code>synchronized</code> blocks guarded
by the same lock execute atomically with respect to one another. In the context of concurrency, atomicity means the
same thing as it does in transactional applications ‐ that a group of statements appear to execute as a single, indivisible unit.
No thread executing a <code>synchronized</code> block can observe another thread to be in the middle of a synchronized block guarded by the same lock.
</details>

```java
public class SynchronizedFactorizer implements Servlet {
    private BigInteger lastNumber;
    private BigInteger[] lastFactors;

    public synchronized void service(ServletRequest req,
        ServletResponse resp)
    {
        BigInteger i = extractFromRequest(req);
        if (i.equals(lastNumber))
        {
            encodeIntoResponse(resp, lastFactors);
        }
        else {
            BigInteger[] factors = factor(i);
            lastNumber = i;
            lastFactors = factors;
            encodeIntoResponse(resp, factors);
        }
    }
}
```

This is unacceptably poor responsive, because the entire service method is synchronized, so only one thread can execute it at a time. A better approach is to synchronize only the critical section of code that accesses shared state.

### Reentrant lock

A <code>ReentrantLock</code> is a mutual exclusion lock (most commonly in Java's <code>java.util.concurrent.locks</code> package) that a thread can acquire multiple times without deadlocking itself. Each acquisition increments an internal hold count, and the lock is released only when a matching number of <code>unlock()</code> calls bring the count back to zero.

#### Key features

1. **Reentrancy:** A thread that already owns the lock can re-enter it (such as in recursive calls or nested locked methods) and check its count with getHoldCount().
2. **Explicit Locking:** Requires calling lock() before a critical section and unlock() in a finally block to prevent leaks on exceptions.
3. **Non-blocking & Timed Attempts:** Supports tryLock() and tryLock(timeout, unit) so threads do not have to wait indefinitely.
4. **Interruptible Waiting:** Allows lockInterruptibly() so a waiting thread can be interrupted while blocked.
5. **Optional Fairness:** new ReentrantLock(true) favors the longest-waiting thread under contention, whereas the default (false) prioritizes higher throughput over strict ordering.
6. **Condition Variables:** Supports newCondition() for multiple wait/signal queues per lock.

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

#### ReentrantLock vs. synchronized

1. Use <code>synchronized</code> for simple mutual exclusion where automatic release and concise syntax are enough.
2. Use <code>ReentrantLock</code> when you need timeouts, tryLock(), interruptible lock acquisition, fair ordering, or separate Condition queues.

### Guarding State with Locks

For each mutable state variable that may be accessed by more than one thread, all accesses (**not only writes but also reads**) to that variable must be
performed with the same lock held. In this case, we say that the variable is guarded by that lock.

Every shared, mutable variable should be guarded by exactly one lock. Make it clear to maintainers which lock that is. A common locking convention is to encapsulate all mutable state within an object and to protect it from concurrent
access by synchronizing any code path that accesses mutable state using the object's intrinsic lock.

For every invariant that involves more than one variable, all the variables involved in that invariant must be guarded by
the same lock.

### Liveness and Performance

Because <code>service</code> is synchronized, only one thread may execute it at once. This subverts the intended use of the servlet
framework ‐ that servlets be able to handle multiple requests simultaneously ‐ and can result in frustrated users if the
load is high enough. If the servlet is busy factoring a large number, other clients have to wait until the current request is
complete before the servlet can start on the new number. If the system has multiple CPUs, processors may remain idle
even if the load is high.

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

<code>CachedFactorizer</code> restructures the servlet to use two separate synchronized blocks, each limited to a
short section of code. One guards the check‐then‐act sequence that tests whether we can just return the cached result,
and the other guards updating both the cached number and the cached factors.

## Sharing Objects

We have seen how synchronized blocks and methods can ensure that operations execute atomically, but it is a
common misconception that synchronized is only about atomicity or demarcating "critical sections". Synchronization
also has another significant, and subtle, aspect: memory visibility. We want not only to prevent one thread from
modifying the state of an object when another is using it, but also to ensure that when a thread modifies the state of an
object, other threads can actually see the changes that were made. But without synchronization, this may not happen.
You can ensure that objects are published safely either by using explicit synchronization or by taking advantage of the
synchronization built into library classes.

### Visibility

When a thread modifies the state of an object, other threads may not see the updated state unless the object is
published safely. Safe publication means that an object is made visible to other threads in a way that guarantees that they will see the most up-to-date state of the object. This can be achieved through synchronization, volatile variables, or using thread-safe data structures.

<code>NoVisibility</code> illustrates what can go wrong when threads share data without synchronization. Two
threads, the main thread and the reader thread, access the shared variables ready and number. The main thread starts
the reader thread and then sets number to 42 and ready to true. The reader thread spins until it sees ready is true, and
then prints out number. While it may seem obvious that NoVisibility will print 42, it is in fact possible that it will print
zero, or never terminate at all! Because it does not use adequate synchronization, there is no guarantee that the values
of ready and number written by the main thread will be visible to the reader thread.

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

`NoVisibility` could loop forever because the value of `ready` might never become visible to the reader thread. Even
more strangely, `NoVisibility` could print zero because the write to ready might be made visible to the reader thread
before the write to number, a phenomenon known as reordering. There is no guarantee that operations in one thread
will be performed in the order given by the program, as long as the reordering is not detectable from within that thread
‐ even if the reordering is apparent to other `threads`. When the main thread writes first to `number` and then to done
without synchronization, the reader thread could see those writes happen in the opposite order ‐ or not at all.

Fortunately, there's an easy way to avoid these complex issues: always use the proper synchronization whenever data is shared across threads.

### Stale Data

In `NoVisibility` when the reader thread examines ready, it may see an out‐of‐date value. Unless synchronization is used
every time a variable is accessed, it is possible to see a stale value for that variable. Worse, staleness is not all‐or-nothing:
a thread can see an up‐to‐date value of one variable but a stale value of another variable that was written first.

#### Non-thread-safe Mutable Integer Holder

```java
@NotThreadSafe
public class MutableInteger {
    private int value;
    public int get() { return value; }
    public void set(int value) { this.value = value; }
}
```

#### Thread-safe Mutable Integer Holder

```java
@ThreadSafe
public class SynchronizedInteger {
    @GuardedBy("this") private int value;
    public synchronized int get() { return value; }
    public synchronized void set(int value) { this.value = value; }
}
```

### Non-atomic 64-bit Operations

The Java Memory Model requires fetch and store operations to be atomic, but for nonvolatile `long` and `double` variables, the JVM is permitted to treat a 64‐bit read or write as two separate 32‐
bit operations. If the reads and writes occur in different threads, it is therefore possible to read a nonvolatile `long` and get back the high 32 bits of one value and the low 32 bits of another.
Thus, even if you don't care about stale values, it is not safe to use shared mutable `long` and `double` variables in multithreaded programs unless they are declared
`volatile` or guarded by a lock.

### Locking and Visibility

Intrinsic locking can be used to guarantee that one thread sees the effects of another in a predictable manner.
When thread A executes a `synchronized` block, and subsequently thread B enters a
`synchronized` block guarded by the same lock, the values of variables that were visible to A prior to releasing the lock
are guaranteed to be visible to B upon acquiring the lock. In other words, everything A did in or prior to a synchronized
block is visible to B when it executes a `synchronized` block guarded by the same lock. Without synchronization, there is
no such guarantee.

![Non-thread-safe](image/visibility_guarantees_for_synchronization.png)

### Volatile Variables

The `volatile` keyword in Java is used to indicate that a variable's value will be modified by different
threads. When a variable is declared as `volatile`, it ensures that all threads see the most up-to-date
value of the variable. This is particularly important for variables that are accessed by multiple threads,
as it prevents the issues of stale data and non-atomic operations.

Volatile variables are not cached in registers or in caches where they are hidden from other
processors, so a read of a volatile variable always returns the most recent write by any thread.

It is not recommend relying too heavily on volatile variables for visibility; code that
relies on volatile variables for visibility of arbitrary state is more fragile and harder to understand than code that uses
locking.

```java
public class VolatileExample {
    private volatile boolean flag = false;

    public void setFlag() {
        flag = true;
    }

    public boolean getFlag() {
        return flag;
    }
}
```

The semantics of `volatile` are not strong enough to make the increment operation (count++) atomic.
Locking can guarantee both visibility and atomicity; volatile variables can only guarantee visibility.

You can use volatile variables only when all the following criteria are met:

1. Writes to the variable do not depend on its current value, or you can ensure that only a single thread ever
   updates the value;
2. The variable does not participate in invariants with other state variables; and
3. Locking is not required for any other reason while the variable is being accessed.

## Immutability

An immutable object is an object whose state cannot be modified after it is created.
Immutable objects are always thread‐safe, their invariants are established by the constructor.
Immutability is not equivalent to simply declaring all fields of an object `final`.
An object whose fields are all `final` may still be mutable, since final fields can hold references
to mutable objects.
An object is immutable if:

1. Its state cannot be modified after construction
2. All its fields are `final` and
3. It is properly constructed (the `this` reference does not escape during construction).

### Immutable Class Built Out of Mutable Underlying Objects.

```java
@Immutable
public final class ThreeStooges {
    private final Set<String> stooges = new HashSet<String>();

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

There is a difference between an object being immutable and the reference to it being
immutable. Program state stored in immutable objects can still be updated by "replacing" immutable objects with a new
instance holding new state.

### Final Fields

The `final` keyword supports the construction of immutable
objects. Final fields can't be modified (although the objects they refer to can be modified if they are mutable), but they
also have special semantics under the Java Memory Model. It is the use of final fields that makes possible the guarantee
of initialization safety that lets immutable objects be freely accessed and shared without
synchronization.

Whenever a group of related data items must be acted on atomically, consider creating an immutable holder class
for them, such as `OneValueCache`.

```java
@Immutable
class OneValueCache {
    private final BigInteger lastNumber;
    private final BigInteger[] lastFactors;

    public OneValueCache(BigInteger i,
        BigInteger[] factors) {
        lastNumber = i;
        lastFactors = Arrays.copyOf(factors, factors.length);
    }
    public BigInteger[] getFactors(BigInteger i) {
        if (lastNumber == null || !lastNumber.equals(i))
            return null;
        else
            return Arrays.copyOf(lastFactors, lastFactors.length);
    }
}
```

When a thread sets the volatile cache field to reference a new `OneValueCache`, the new cached data becomes immediately
visible to other threads. The cache‐related operations cannot interfere with each other because `One-ValueCache` is immutable and the cache
field is accessed only once in each of the relevant code paths. This combination of an immutable holder object for
multiple state variables related by an invariant, and a volatile reference used to ensure its timely visibility, allows
`VolatileCachedFactorizer` to be thread‐safe even though it does no explicit locking.

```java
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

## Composing Objects

We don't want to have to analyze
each memory access to ensure that our program is thread‐safe; we want to be able to take thread‐safe components and
safely compose them into larger components or programs.

Encapsulation makes it possible to determine that a class is thread‐safe without having to examine the entire program.
The design process for a thread‐safe class should include these three basic elements:

1. Identify the variables that form the object's state;
2. Identify the invariants that constrain the state variables;
3. Establish a policy for managing concurrent access to the object's state.

## Task Execution

### Executing Tasks in Threads

The first step in organizing a program around task execution is identifying sensible task boundaries.
Ideally, tasks are independent activities: work that doesn't depend on the state, result, or side effects of
other tasks. Independence facilitates concurrency, as independent tasks can be executed in parallel if there
are adequate processing resources.

Server applications should exhibit both good throughput and good responsiveness under normal load. Application
providers want applications to support as many users as possible, so as to reduce provisioning costs per user;
users want to get their response quickly. Further, applications should exhibit graceful degradation as they
become overloaded, rather than simply falling over under heavy load. Choosing good task boundaries, coupled
with a sensible task execution policy, can help achieve these goals.

### Executing Tasks Sequentially

There are a number of possible policies for scheduling tasks within an application, some of which exploit the
potential for concurrency better than others. The simplest is to execute tasks sequentially in a single thread.
`SingleThreadWebServer` processes its tasks ‐ HTTP requests arriving on port 80 ‐ sequentially.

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

`SingleThreadedWebServer` is simple and theoretically correct, but would perform poorly in production because
it can handle only one request at a time. The main thread alternates between accepting connections and
processing the associated request. While the server is handling a request, new connections must wait until it
finishes the current request and calls `accept` again. This might work if request processing were so fast
that `handleRequest` effectively returned immediately, but this doesn't describe any web server in the real
world.

### Explicitly Creating Threads for Tasks

A more responsive approach is to create a new thread for servicing each request, as shown in `ThreadPerTaskWebServer`.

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

`ThreadPerTaskWebServer` is similar in structure to the single‐threaded version ‐ the main thread still
alternates between accepting an incoming connection and dispatching the request. The difference is that for
each connection, the main loop creates a new thread to process the request instead of processing it within the
main thread. This has three main consequences:

1. Task processing is offloaded from the main thread, enabling the main loop to resume waiting for the next
   incoming connection more quickly. This enables new connections to be accepted before previous requests
   complete, improving responsiveness.
2. Tasks can be processed in parallel, enabling multiple requests to be serviced simultaneously. This may
   improve throughput if there are multiple processors, or if tasks need to block for any reason such as I/O
   completion, lock acquisition, or resource availability.
3. Task‐handling code must be thread‐safe, because it may be invoked concurrently for multiple tasks.

Under light to moderate load, the thread‐per‐task approach is an improvement over sequential execution.
As long as the request arrival rate does not exceed the server's capacity to handle requests, this approach
offers better responsiveness and throughput.

### Disadvantages of Unbounded Thread Creation

Thread-per-task works in prototypes but fails in production for three reasons:

1. **Lifecycle overhead:** Creating and tearing down threads costs time and JVM/OS work. For frequent,
   lightweight requests, that cost adds up.
2. **Resource consumption:** Active threads use memory. More runnable threads than CPUs means idle threads,
   GC pressure, and CPU contention. Past the point where the CPUs are busy, extra threads hurt performance.
3. **Stability:** The number of threads is limited by the platform, JVM settings, and stack size. Hitting the
   limit usually causes an `OutOfMemoryError`, which is risky to recover from.

The core problem is that nothing bounds thread creation except incoming request rate. Heavy traffic, from a
malicious user or just many ordinary ones, can crash the server. The fix is to cap the thread count (for
example with a thread pool) and test that the cap holds under load.

## The Executor Framework

Tasks are logical units of work, and threads are a mechanism by which tasks can run asynchronously. We've
examined two policies for executing tasks using threads ‐ execute tasks sequentially in a single thread, and
execute each task in its own thread. Both have serious limitations: the sequential approach suffers from poor
responsiveness and throughput, and the thread‐per‐task approach suffers from poor resource management.

We use bounded queues to prevent an overloaded application from running out of memory.
Thread pools offer the same benefit for thread management, and `java.util.concurrent` provides a flexible
thread pool implementation as part of the `Executor` framework. The primary abstraction for task execution in
the Java class libraries is not Thread, but Executor.

```java
public interface Executor {
    void execute(Runnable command);
}
```

`Executor` may be a simple interface, but it forms the basis for a flexible and powerful framework for
asynchronous task execution that supports a wide variety of task execution policies. It provides a standard
means of decoupling task submission from task execution, describing tasks with Runnable. The `Executor`
implementations also provide lifecycle support and hooks for adding statistics gathering, application
management, and monitoring. Executor is based on the producer‐consumer pattern, where activities that submit
tasks are the producers (producing units of work to be done) and the threads that execute tasks are the
consumers (consuming those units of work). Using an Executor is usually the easiest path to implementing a
producer‐consumer design in your application.

### Example: Web Server Using Executor

Building a web server with an `Executor` is easy. `TaskExecutionWebServer` replaces the hard‐coded thread
creation with an `Executor`. In this case, we use one of the standard `Executor` implementations, a fixed‐size
thread pool with 100 threads.

In `TaskExecutionWebServer`, submission of the request‐handling task is decoupled from its execution using an
`Executor`, and its behavior can be changed merely by substituting a different `Executor` implementation. Changing
`Executor` implementations or configuration is far less invasive than changing the way tasks are submitted; `Executor`
configuration is generally a one‐time event and can easily be exposed for deployment‐time configuration, whereas task
submission code tends to be strewn throughout the program and harder to expose.

```java
public class TaskExecutionWebServer {
    private static final int NTHREADS = 100;
    private final Executor executor = Executors.newFixedThreadPool(NTHREADS);

    public static void main(String[] args) throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (true) {
            final Socket connection = socket.accept();
            Runnable task = new Runnable() {
                public void run() {
                    processRequest(connection);
                }
            };
            executor.execute(task);
        }
    }
}
```

We can easily modify `TaskExecutionWebServer` to behave like `ThreadPer-TaskWebServer` by substituting an
`Executor` that creates a new thread for each request. Writing such an `Executor` is trivial, as shown in
`ThreadPerTaskExecutor`.

```java
public class ThreadPerTaskExecutor implements Executor {
    public void execute(Runnable r) {
        new Thread(r).start();
    }
}
```

Similarly, it is also easy to write an `Executor` that would make `TaskExecutionWebServer` behave like the
single threaded version, executing each task synchronously before returning from execute, as shown in
`WithinThreadExecutor`.

```java
public class WithinThreadExecutor implements Executor {
    public void execute(Runnable r) {
        r.run();
    }
}
```

### Execution Policies

The value of decoupling submission from execution is that it lets you easily specify, and subsequently change
without great difficulty, the execution policy for a given class of tasks. An execution policy specifies the
"what, where, when, and how" of task execution, including:

1. In what thread will tasks be executed?
2. In what order should tasks be executed (FIFO, LIFO, priority order)?
3. How many tasks may execute concurrently?
4. How many tasks may be queued pending execution?
5. If a task has to be rejected because the system is overloaded, which task should be selected as the victim, and
   how should the application be notified?
6. What actions should be taken before or after executing a task?

Execution policies are a resource management tool, and the optimal policy depends on the available computing
resources and your quality‐of‐service requirements. By limiting the number of concurrent tasks, you can ensure that the
application does not fail due to resource exhaustion or suffer performance problems due to contention for scarce
resources. Separating the specification of execution policy from task submission makes it practical to select an
execution policy at deployment time that is matched to the available hardware.

Whenever you see code of the form: `new Thread(runnable).start()` and you think you might at some point want a more
flexible execution policy, seriously consider replacing it with the use of an `Executor`.

### Thread Pools

A **thread pool** is a set of reusable worker threads bound to a work queue. Each worker takes a task, runs it, and waits for the next one.

**Why use a pool instead of one thread per task?**

- **Lower overhead:** threads are reused, so creation and teardown costs are spread across tasks
- **Faster response:** a thread is often already waiting when a request arrives
- **Resource control:** a tuned size keeps CPUs busy without exhausting memory
- **Stability:** performance degrades more gracefully under heavy load
- **Manageability:** `Executor` makes tuning, monitoring, logging and error reporting easier

**Factory methods in `Executors`**

| Method                    | Behavior                                                                  |
| ------------------------- | ------------------------------------------------------------------------- |
| `newFixedThreadPool`      | Grows to a fixed size, then holds it; replaces threads that die           |
| `newCachedThreadPool`     | Adds and removes threads with demand; no upper limit                      |
| `newSingleThreadExecutor` | One worker; runs tasks sequentially in queue order (FIFO, LIFO, priority) |
| `newScheduledThreadPool`  | Fixed size; supports delayed and periodic tasks                           |

`newFixedThreadPool` and `newCachedThreadPool` return a `ThreadPoolExecutor`, which you can also configure directly.

**Example**

```java
ExecutorService exec = Executors.newFixedThreadPool(100);
exec.execute(() -> handleRequest(connection)); // queued, then run by a worker
```

**Caveat**

A bounded pool does not mean a bounded queue. `newFixedThreadPool` uses an unbounded queue, so sustained overload can still exhaust memory. In production, consider `ThreadPoolExecutor` with a bounded queue and a rejection policy:

```java
ExecutorService exec = new ThreadPoolExecutor(
        100, 100,
        0L, TimeUnit.MILLISECONDS,
        new ArrayBlockingQueue<>(1000),
        new ThreadPoolExecutor.CallerRunsPolicy());
```

### Executor Lifecycle

**Executor Shutdown**

The JVM can't exit while non-daemon threads are running, so an unused `Executor` should be shut down. `ExecutorService` extends `Executor` to manage this.

**Lifecycle**

**Running → Shutting down → Terminated**

```java
public interface ExecutorService extends Executor {
    void shutdown();
    List<Runnable> shutdownNow();
    boolean isShutdown();
    boolean isTerminated();
    boolean awaitTermination(long timeout, TimeUnit unit)
        throws InterruptedException;
    // ... additional convenience methods for task submission
}
```

| Method               | Behavior                                                                    |
| -------------------- | --------------------------------------------------------------------------- |
| `shutdown()`         | Graceful: rejects new tasks, finishes running and queued ones               |
| `shutdownNow()`      | Abrupt: tries to cancel running tasks and returns the queued ones unstarted |
| `isShutdown()`       | `true` once shutdown has begun                                              |
| `isTerminated()`     | `true` once all tasks have finished after shutdown                          |
| `awaitTermination()` | Blocks until termination, timeout or interrupt                              |

Tasks submitted after shutdown go to the rejection handler, which by default throws `RejectedExecutionException`.

**Common pattern**

**Web server example**

```java
class LifecycleWebServer {
    private final ExecutorService exec = ...;
    public void start() throws IOException {
        ServerSocket socket = new ServerSocket(80);
        while (!exec.isShutdown()) {
            try {
                final Socket conn = socket.accept();
                exec.execute(new Runnable() {
                    public void run() { handleRequest(conn); }
                });
            }
            catch (RejectedExecutionException e) {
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

**Caveats**

- `stop()` doesn't unblock `socket.accept()`, so the loop only exits after another connection arrives. Closing the server socket in `stop()` fixes this (then handle the resulting `SocketException`).
- `shutdownNow()` can't force a thread to stop. Tasks must respond to interruption.
- Since Java 19, `ExecutorService` is `AutoCloseable`, so try-with-resources can shut it down and wait.

### Resultbearing Tasks: `Callable` and `Future`

The `Executor` framework uses `Runnable` as its basic task representation. `Runnable` is a fairly limiting abstraction; `run`
cannot return a value or throw checked exceptions, although it can have side effects such as writing to a log file or
placing a result in a shared data structure.

Many tasks are effectively deferred computations ‐ executing a database query, fetching a resource over the network,
or computing a complicated function. For these types of tasks, `Callable` is a better abstraction: it expects that the main
entry point, call, will return a value and anticipates that it might throw an exception. `Executors` includes several
utility methods for wrapping other types of tasks, including `Runnable` and `java.security.PrivilegedAction`, with a
Callable.

`Runnable` and `Callable` describe abstract computational tasks. Tasks are usually finite: they have a clear starting point
and they eventually terminate. The lifecycle of a task executed by an Executor has four phases: created, submitted,
started, and completed. Since tasks can take a long time to run, we also want to be able to cancel a task. In the
Executor framework, tasks that have been submitted but not yet started can always be cancelled, and tasks that have
started can sometimes be cancelled if they are responsive to interruption. Cancelling a task that has already completed
has no effect. (Cancellation is covered in greater detail in Chapter 7.)

`Future` represents the lifecycle of a task and provides methods to test whether the task has completed or been
cancelled, retrieve its result, and cancel the task. `Callable` and `Future` are shown in Listing 6.11. Implicit in the
specification of `Future` is that task lifecycle can only move forwards, not backwards ‐ just like the `ExecutorService`
lifecycle. Once a task is completed, it stays in that state forever.

The behavior of `get` varies depending on the task state (not yet started, running, completed). It returns immediately or
throws an `Exception` if the task has already completed, but if not it blocks until the task completes. If the task
completes by throwing an exception, `get` rethrows it wrapped in an ExecutionException; if it was cancelled, `get`
throws CancellationException. If `get` throws ExecutionException, the underlying exception can be retrieved with
getCause.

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

There are several ways to create a `Future` to describe a task. The `submit` methods in `ExecutorService` all return a
Future, so that you can submit a `Runnable` or a `Callable` to an executor and get back a `Future` that can be used to
retrieve the result or cancel the task. You can also explicitly instantiate a `FutureTask` for a given `Runnable` or Callable.
(Because `FutureTask` implements Runnable, it can be submitted to an `Executor` for execution or executed directly by
calling its `run` method.)

As of Java 6, `ExecutorService` implementations can override `newTaskFor` in AbstractExecutorService to control
instantiation of the `Future` corresponding to a submitted `Callable` or `Runnable`. The default implementation just
creates a new `FutureTask`.

```java
protected <T> RunnableFuture<T> newTaskFor(Callable<T> task) {
    return new FutureTask<T>(task);
}
```

Submitting a `Runnable` or `Callable` to an Executor constitutes a safe publication (see Section 3.5) of the `Runnable` or
`Callable` from the submitting thread to the thread that will eventually execute the task. Similarly, setting the result
value for a `Future` constitutes a safe publication of the result from the thread in which it was computed to any thread
that retrieves it via get.

## Code

```{code-cell} ipython3
import numpy as np

x = np.linspace(0, 2 * np.pi, 5)
np.sin(x).round(3)
```

## A plot

```{code-cell} ipython3
import matplotlib.pyplot as plt

t = np.linspace(0, 2 * np.pi, 200)
plt.plot(t, np.sin(t))
plt.xlabel("t")
plt.ylabel("sin(t)")
plt.show()
```

## Tabs for variants

Use tabs when the same idea has several implementations (for example,
different frameworks):

::::{tab-set}
:::{tab-item} NumPy

```python
np.mean([1, 2, 3])
```

:::
:::{tab-item} Pure Python

```python
sum([1, 2, 3]) / 3
```

:::
::::

## Summary

- One Markdown file per section.
- Code cells are executed during the build.

## Exercises

1. Change the plot above to show $\cos(t)$.
