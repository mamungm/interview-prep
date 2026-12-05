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

# JAVA Concurrency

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

Atomicity means an operation  either completes entirely or doesn't happen at all, and no other thread or process can see it half-done.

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

#### Immutable Class Built Out of Mutable Underlying Objects.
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

The `final` keyword  supports the construction of immutable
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
