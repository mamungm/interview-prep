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
