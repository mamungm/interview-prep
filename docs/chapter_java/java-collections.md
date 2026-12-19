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

# Java Collections

The Java Collections Framework is a set of interfaces and classes in the packages `java.util` and `java.util.concurrent`. They provide client programs with various models of how to organize their objects, and various implementations of each model.

Key characteristics:

1. A collection is an object that gives access to a group of objects so they can be processed in a uniform way. The
   framework gives all collection types one consistent set of design rules, so they work together.
2. The framework is built around **interfaces**. Choose the interface that matches the behavior you need
   (`Set`, `List`, `Queue`, `Map`, ...), then choose an implementation. Declare variables with the interface type.
3. `Collection` is the central interface for everything except `Map`. It has no direct implementations; every concrete
   class implements one of its subinterfaces.
4. `Iterable` lives in `java.lang`, outside the framework. It is the contract that lets any class be the target of a
   for-each loop.
5. There is no "best" implementation. Each one trades speed on some operations for speed on others, so the choice
   depends on which operations your application uses most.
6. Most collections are **not thread-safe**. `java.util.concurrent` adds collections designed for use by several threads.
7. Java 21 added the **sequenced** interfaces (`SequencedCollection`, `SequencedSet`, `SequencedMap`) for collections
   that have a defined order.

The main interfaces (an interface listed under another one extends it, and a note shows any second parent):

```text
Iterable
└─ Collection
   ├─ Set                           no duplicates, order not significant
   │   └─ SequencedSet              (also a SequencedCollection)
   │       └─ NavigableSet          sorted, with floor/ceiling/range views
   ├─ Queue                         producers add at the tail, consumers remove from the head
   │   ├─ Deque                     (also a SequencedCollection) both ends
   │   │   └─ BlockingDeque         (also a BlockingQueue)
   │   └─ BlockingQueue             put/take wait instead of failing
   └─ SequencedCollection           Java 21: first/last access and reversed()
       ├─ List                      indexed, duplicates allowed
       ├─ Deque
       └─ SequencedSet

Map                                 key-value entries, NOT a Collection
├─ SequencedMap                     Java 21
│   └─ NavigableMap                 keys sorted, with floor/ceiling/range views
└─ ConcurrentMap                    atomic compound operations
    └─ ConcurrentNavigableMap       (also a NavigableMap)
```

All examples in this document use one scenario: a small **bank payment processor**. Payments arrive, wait for review,
settle or fail, and are recorded against customer accounts. Each section answers a question that the bank has to answer,
so the choice of collection type is always driven by the question:

```text
 incoming payments
        │  offer(...)
        ▼
 ┌─────────────────────┐   poll()   ┌───────────────────────┐
 │ Queue  (intake)     │───────────▶│ PriorityQueue         │  largest pending amount first
 │ BlockingQueue       │            │ (manual review)       │
 └─────────────────────┘            └───────────┬───────────┘
                                                │ settle / fail
              ┌─────────────────────────────────┼──────────────────────────┐
              ▼                                 ▼                          ▼
 ┌─────────────────────┐        ┌───────────────────────────┐   ┌──────────────────────┐
 │ List                │        │ Map                       │   │ Set                  │
 │ payment history     │        │ account → total volume    │   │ accounts under fraud │
 │ (order, duplicates) │        │ (fast lookup by key)      │   │ review (no repeats)  │
 └─────────────────────┘        └───────────────────────────┘   └──────────────────────┘
        ▲                                 ▲
        │ Deque: last 3 payments          │ NavigableMap: fee tier by amount
        │ (newest first, drop oldest)     │ LinkedHashMap: request-id cache (LRU)
```

Each section shows a short excerpt that uses the shared `PAYMENTS` list defined below. The complete program is a single
`JavaCollections.java` file and runs with `java JavaCollections.java` (Java 21+). Every excerpt lives inside the class
`JavaCollections`, and every output below comes from running that program.

## The Bank Payment Data

```java
enum Channel { CARD, WIRE, ACH }
enum Status { PENDING, SETTLED, FAILED }

record Payment(String id, String account, Channel channel, BigDecimal amount, Status status) {}

static Payment pay(String id, String account, Channel channel, String amount, Status status) {
    return new Payment(id, account, channel, new BigDecimal(amount), status);
}

static final List<Payment> PAYMENTS = List.of(
    pay("P1", "ACC-1", Channel.CARD, "120.00",  Status.SETTLED),
    pay("P2", "ACC-2", Channel.WIRE, "5000.00", Status.PENDING),
    pay("P3", "ACC-1", Channel.ACH,  "75.50",   Status.SETTLED),
    pay("P4", "ACC-3", Channel.CARD, "20.00",   Status.FAILED),
    pay("P5", "ACC-2", Channel.CARD, "310.25",  Status.PENDING),
    pay("P6", "ACC-1", Channel.WIRE, "900.00",  Status.PENDING)
);
```

```text
payments:              6
accounts:              3
pending:               3
total amount:          6425.75
```

**Explanation:** `Payment` is a `record` (an immutable data class), so `p.amount()` and `p.id()` are generated
accessors, and `equals()` and `hashCode()` are generated from all five fields. Money uses `BigDecimal` because
`double` cannot represent amounts such as `0.10` exactly. The list has six payments for three accounts:

| Id | Account | Channel | Amount  | Status  |
|----|---------|---------|---------|---------|
| P1 | ACC-1   | CARD    | 120.00  | SETTLED |
| P2 | ACC-2   | WIRE    | 5000.00 | PENDING |
| P3 | ACC-1   | ACH     | 75.50   | SETTLED |
| P4 | ACC-3   | CARD    | 20.00   | FAILED  |
| P5 | ACC-2   | CARD    | 310.25  | PENDING |
| P6 | ACC-1   | WIRE    | 900.00  | PENDING |

`ids(...)` and `attempt(...)` used in the excerpts are two small helpers: `ids` lists the payment ids of a collection,
and `attempt` runs an action and returns either its result or the name of the exception it threw.

## Choosing a Collection Type

Start from the question, not from the class name.

| Question the bank asks                             | Interface               | Why                                             |
|----------------------------------------------------|-------------------------|-------------------------------------------------|
| Which accounts are under fraud review?             | `Set`                   | Membership matters, duplicates do not           |
| What is the full payment history, in order?        | `List`                  | Order and duplicates matter, access by position |
| What is the total volume of one account?           | `Map`                   | Direct lookup by key                            |
| Which pending payment should a person review next? | `Queue` (priority)      | Hand work from producers to consumers           |
| Which were the last three payments, newest first?  | `Deque`                 | Add at one end, drop at the other               |
| Which fee tier applies to an amount?               | `NavigableMap`          | Find the nearest key below a value              |
| Have we already processed this request id?         | `Map` (`LinkedHashMap`) | Lookup plus eviction of the oldest entries      |

A decision path for the most common situations:

```text
Need key → value lookup?
├─ yes ─ keys sorted / nearest-key search?  ── yes ─▶ TreeMap   (ConcurrentSkipListMap if threaded)
│        keys are enum constants?           ── yes ─▶ EnumMap
│        need insertion/access order?       ── yes ─▶ LinkedHashMap
│        several threads?                   ── yes ─▶ ConcurrentHashMap
│        otherwise                                 ─▶ HashMap
└─ no
   Elements wait to be processed?
   ├─ yes ─ priority order?        ── yes ─▶ PriorityQueue
   │        threads hand off work? ── yes ─▶ ArrayBlockingQueue / LinkedBlockingQueue
   │        otherwise                     ─▶ ArrayDeque (queue, stack or both ends)
   └─ no
      Duplicates allowed, order matters? ── yes ─▶ ArrayList  (CopyOnWriteArrayList if reads ≫ writes)
      otherwise (a Set)
         sorted?              ── yes ─▶ TreeSet
         enum constants?      ── yes ─▶ EnumSet
         keep insertion order ── yes ─▶ LinkedHashSet
         otherwise                   ─▶ HashSet
```

## The Collection Interface

`Collection` exposes the core operations that every non-`Map` collection supports. They fall into groups.

```java
Collection<Payment> inbox = new ArrayList<>(PAYMENTS);        // conversion constructor
boolean changed = inbox.removeIf(p -> p.status() == Status.FAILED);
boolean hasP1 = inbox.contains(PAYMENTS.get(0));              // uses equals(): records compare every field
boolean hasP4 = inbox.contains(PAYMENTS.get(3));
```

```text
removeIf changed:      true
size:                  5
contains P1:           true
contains P4:           false
ids:                   [P1, P2, P3, P5, P6]
```

**Explanation:**

1. **Adding:** `add` and `addAll` guarantee that the element is in the collection afterwards. They return `false` when
   the call succeeded without changing anything (for example, adding a duplicate to a `Set`).
2. **Removing:** `clear`, `remove`, `removeAll`, `retainAll` and `removeIf`. `removeIf` takes a `Predicate` and returns
   `true` if anything was removed.
3. **Querying:** `contains`, `containsAll`, `isEmpty` and `size`. `contains` relies on `equals()`, which is why a
   `record` such as `Payment` works as expected.
4. **Exporting:** `iterator()`, `spliterator()`, `stream()` and `toArray()` hand the elements to other code.
5. A conversion constructor such as `new ArrayList<>(PAYMENTS)` copies the elements of any `Collection` into a new one.

The difference between removing one element and removing every match is a frequent source of bugs:

```java
List<String> refs = new ArrayList<>(List.of("P1", "P2", "P1"));
refs.remove("P1");                       // removes ONE matching element
```

```text
remove("P1"):          [P2, P1]
removeAll(P1):         [P2]
```

```java
refs.removeAll(List.of("P1"));           // removes EVERY matching element
```

**Explanation:** `remove(Object)` removes a single matching element, while `removeAll(Collection)` removes every
occurrence of every element it is given. The removal methods accept any object type (not only `E`), because they only
compare with `equals()`. The adding methods are strictly typed, so you cannot add the wrong type.

## Iterators and Fail-Fast Behavior

An `Iterator` offers a uniform way to walk through any collection: `hasNext()`, `next()` and `remove()`. The for-each
statement uses it behind the scenes for anything that is `Iterable`. Use an explicit iterator only when you need to
remove elements while looping (and `ListIterator` for lists, which can also add and replace).

```java
List<Payment> work = new ArrayList<>(PAYMENTS);
Iterator<Payment> it = work.iterator();
while (it.hasNext()) {
    if (it.next().status() == Status.FAILED) {
        it.remove();                     // the only safe way to remove while iterating
    }
}
```

```java
String outcome;
try {
    for (Payment p : work) {
        if (p.status() == Status.SETTLED) {
            work.remove(p);              // structural change behind the iterator's back
        }
    }
    outcome = "no exception";
} catch (ConcurrentModificationException e) {
    outcome = "ConcurrentModificationException";
}
```

```text
iterator.remove:       [P1, P2, P3, P5, P6]
foreach + remove:      ConcurrentModificationException
```

```text
 list.iterator()    remembers the list's modification count        expected = 7
 list.remove(p)     structural change behind the iterator's back   count    = 8
 it.next()          expected (7) ≠ count (8)                       → ConcurrentModificationException
 it.remove()        removes AND updates the iterator's expectation → no exception
```

**Explanation:**

1. The general-purpose collections (`ArrayList`, `HashMap`, ...) have **fail-fast** iterators. Each call checks whether
   the collection was structurally changed (elements added or removed) since the iterator last looked, and throws
   `ConcurrentModificationException` if it was.
2. This is a bug detector, not a thread-safety feature. The exception often appears in single-threaded code that removes
   an element inside a for-each loop. Fail-fast behavior is not guaranteed by the contract.
3. Removing through `iterator.remove()` is safe because the iterator knows about the change. `removeIf` does the same job in
   one call.
4. The concurrent collections use other policies (snapshot or weakly consistent iterators). See
   [Thread Safety and Concurrent Collections](#thread-safety-and-concurrent-collections).

### Fail-Fast vs Fail-Safe

Interviews often ask for "fail-fast versus fail-safe" iterators. *Fail-fast* is a real term from the documentation.
*Fail-safe* is an informal label: the Java documentation instead describes concurrent iterators as **snapshot** or
**weakly consistent**. The idea is the same in each case: what happens when the collection changes during iteration?

| Informal name | Official behavior | Collections                                                           | When the collection changes while iterating                |
|---------------|-------------------|-----------------------------------------------------------------------|------------------------------------------------------------|
| Fail-fast     | Fail-fast         | `ArrayList`, `HashMap`, `HashSet`, `TreeMap`                          | Throws `ConcurrentModificationException` (best effort)     |
| Fail-safe     | Snapshot          | `CopyOnWriteArrayList`, `CopyOnWriteArraySet`                         | Iterates over a copy taken at creation; never sees changes |
| Fail-safe     | Weakly consistent | `ConcurrentHashMap`, `ConcurrentSkipListMap`, `ConcurrentLinkedQueue` | Never throws; may or may not show later changes            |

```java
Map<String, Integer> plain = new HashMap<>(Map.of("ACC-1", 1, "ACC-2", 2));
String plainResult;
try {
    for (String k : plain.keySet()) {
        plain.put("ACC-3", 3);                                       // structural change while iterating
    }
    plainResult = "no exception";
} catch (ConcurrentModificationException e) {
    plainResult = "ConcurrentModificationException";
}

Map<String, Integer> concurrent = new ConcurrentHashMap<>(Map.of("ACC-1", 1, "ACC-2", 2));
String concurrentResult;
try {
    for (String k : concurrent.keySet()) {
        concurrent.put("ACC-3", 3);                                  // same change, weakly consistent iterator
    }
    concurrentResult = "no exception";
} catch (ConcurrentModificationException e) {
    concurrentResult = "ConcurrentModificationException";
}
```

```text
HashMap:               ConcurrentModificationException
ConcurrentHashMap:     no exception
concurrent keys now:   [ACC-1, ACC-2, ACC-3]
```

**Explanation:**

1. Both loops make the same change (adding `ACC-3` while iterating). The `HashMap` iterator notices that its modification
   count changed and throws on the next step, but the `ConcurrentHashMap` iterator carries on.
2. "Fail-safe" does **not** mean the iterator sees everything. A snapshot iterator ignores later changes completely, and a
   weakly consistent one may show some of them. Neither throws, which is the only thing they have in common.
3. Fail-fast is a bug detector, so you cannot rely on it for correctness. See the copy-on-write example in
   [Thread Safety and Concurrent Collections](#thread-safety-and-concurrent-collections) for the snapshot case.

## Behind the Interfaces

Interfaces define behavior. Implementations decide which operations are cheap, so it helps to know the four structures
behind them.

| Structure        | Strong at                                  | Weak at                                | Used by                                                                                       |
|------------------|--------------------------------------------|----------------------------------------|-----------------------------------------------------------------------------------------------|
| Array            | Access and iteration by position           | Insert/remove in the middle            | `ArrayList`, `ArrayDeque`, `ArrayBlockingQueue`, `EnumSet`, `EnumMap`, `CopyOnWriteArrayList` |
| Linked list      | Insert/remove once you hold the position   | Access by position (walk from the end) | `LinkedList`, `LinkedBlockingQueue`, `ConcurrentLinkedQueue`                                  |
| Tree / skip list | Keeping elements sorted, search by content | Slower than hashing for plain lookup   | `TreeSet`, `TreeMap`, `ConcurrentSkipListSet/Map`; `PriorityQueue` uses a heap                |
| Hash table       | Lookup, insert and remove by content       | No order, no access by position        | `HashSet`, `HashMap`, `LinkedHashSet/Map`, `ConcurrentHashMap`                                |

```text
ArrayList: one array, remove(1) shifts everything after it
   before        [P1][P2][P3][P4]
   remove(1)          └──┬──┘ shift left
   after         [P1][P3][P4][  ]

LinkedList: cells with links, removal rewires two links but get(i) must walk
   head ─▶ [P1] ⇄ [P2] ⇄ [P3] ⇄ [P4] ◀─ tail

Hash table (illustrative): index = f(hashCode), then equals() inside the bucket
   index 0   ─▶ "ACC-2"
   index 1
   index 2   ─▶ "ACC-1" ─▶ "ACC-3"        two keys in one bucket: compared with equals()
   index 3
   contains("ACC-3"):  hashCode → bucket 2 → walk the bucket using equals()

Tree (TreeSet / TreeMap): left = smaller, right = larger, so ordered search is O(log n)
                 [ 310.25 ]
                 /        \
          [ 75.50 ]      [ 900.00 ]
           /     \               \
     [ 20.00 ] [ 120.00 ]     [ 5000.00 ]
```

### The equals/hashCode Contract

Hashed collections locate an element with two steps: `hashCode()` picks the bucket and `equals()` finds the element
inside it. The rule that must hold: **if two objects are equal, they must return the same hash code**. A class that
overrides `equals()` without `hashCode()` breaks every hashed collection. A second, subtler rule applies to every
collection that organizes elements by content (hash sets, hash maps, sorted sets and maps, priority queues): the fields
used for positioning must not change while the object is in the collection.

```java
static class AccountRef {                    // equals() without hashCode(): broken
    final String number;
    AccountRef(String number) { this.number = number; }
    @Override public boolean equals(Object o) {
        return o instanceof AccountRef a && a.number.equals(number);
    }
}

static class MutableRef {                    // hashCode() depends on a field that changes
    String number;
    MutableRef(String number) { this.number = number; }
    @Override public boolean equals(Object o) {
        return o instanceof MutableRef m && m.number.equals(number);
    }
    @Override public int hashCode() { return number.hashCode(); }
}

record GoodRef(String number) {}             // a record generates equals() and hashCode() together
```

```java
Set<AccountRef> broken = new HashSet<>();
broken.add(new AccountRef("ACC-1"));
boolean brokenFound = broken.contains(new AccountRef("ACC-1"));

Set<GoodRef> good = new HashSet<>();
good.add(new GoodRef("ACC-1"));
boolean goodFound = good.contains(new GoodRef("ACC-1"));

Set<MutableRef> mutable = new HashSet<>();
MutableRef key = new MutableRef("ACC-1");
mutable.add(key);
key.number = "ACC-2";                    // key changed AFTER it was stored
```

```text
equals only:           false
record key:            true
mutated, same obj:     false
mutated, new ACC-2:    false
mutated, new ACC-1:    false
set size:              1
```

**Explanation:**

1. `AccountRef` overrides `equals()` only. Its inherited `hashCode()` differs for two equal-looking objects, so the
   lookup normally goes to the wrong bucket and `contains` returns `false`.
2. A `record` generates both methods from the same fields, so `GoodRef` just works.
3. `MutableRef` is correct until its `number` changes. The object stays in the bucket for the old hash code, so no lookup
   finds it again, not even with the same object. The set still counts it (`set size` is 1): it is effectively lost.
4. Rule of thumb: keys of a `Map` and elements of a `Set` should be immutable. Records with immutable components are ideal.

### Cost of Operations

Costs are described with the O-notation, which says how the work grows when the data grows.

| Class      | Meaning      | If N doubles            | Example                              |
|------------|--------------|-------------------------|--------------------------------------|
| O(1)       | Constant     | Unchanged               | Hash lookup, `ArrayList.get`         |
| O(log N)   | Logarithmic  | Grows by a constant     | `TreeMap.get`, `PriorityQueue.offer` |
| O(N)       | Linear       | Doubles                 | `List.contains`, scan a list         |
| O(N log N) | Linearithmic | A bit more than doubles | Sorting a list                       |
| O(N²)      | Quadratic    | Four times              | Nested loop over the same list       |

`ArrayList.add` at the end is **amortized** O(1): an occasional expensive step (copy into a bigger array) is spread over
all the cheap ones. Big-O is a guide for design, not a replacement for measuring. It ignores constant factors, cache
behavior and parallelism, and the cost of a whole use case (such as iterating a million payments) matters more than the
cost of one operation. Arrays are friendly to the CPU cache, and linked structures are not, which is one reason
`ArrayList` usually beats `LinkedList` in practice.

### Views

A **view** is a collection that does not hold data of its own. It presents another structure in a different way, and
changes made through one are visible in the other. Each view has its own rules about which changes it allows, which is why
some methods in the interfaces are marked *optional* and throw `UnsupportedOperationException`.

```text
 backing structure             view                         what the view allows
 ─────────────────────────────────────────────────────────────────────────────────────
 Payment[]                ◀──▶ Arrays.asList(array)         set / get yes, add / remove no
 Map                      ◀──▶ keySet(), values(), entrySet()   remove yes, add no
 List                     ◀──▶ subList(from, to)           most changes, written through
 List                     ──▶  Collections.unmodifiableList read-only, but follows the original
 List                     ─copy▶ List.copyOf(list)          independent snapshot, never changes
```

```java
Payment[] ledger = PAYMENTS.toArray(new Payment[0]);
List<Payment> window = Arrays.asList(ledger);            // a view, not a copy
window.set(0, ledger[1]);                                // writes through to the array
```

```java
ledger[2] = ledger[5];                                   // and the other direction
```

```text
array[0] after set:    P2
list.get(2):           P6
list.add:              UnsupportedOperationException
```

```java
Map<String, Integer> limits = new TreeMap<>(Map.of("ACC-1", 1000, "ACC-2", 5000, "ACC-3", 100));
limits.keySet().remove("ACC-3");                         // removing from the key view removes the entry
limits.values().removeIf(v -> v > 4000);                 // so does removing from the values view
```

```text
limits:                {ACC-1=1000}
```

```java
List<String> internal = new ArrayList<>(List.of("P1"));
List<String> readOnlyView = Collections.unmodifiableList(internal);   // a view
List<String> snapshot = List.copyOf(internal);                        // an independent copy
internal.add("P2");
```

```text
read-only view:        [P1, P2]
snapshot copy:         [P1]
view.add:              UnsupportedOperationException
```

**Explanation:**

1. `Arrays.asList` wraps the array: writes go both ways, but the size is fixed, so `add` fails.
2. Removing from `keySet()`, `values()` or `entrySet()` removes the entry from the map. Adding through them is not
   allowed.
3. `unmodifiableList` blocks changes **through the view**, but the owner can still change the underlying list, and the view
   shows it. `List.copyOf` makes an independent, unmodifiable copy.

### Immutable and Unmodifiable

Java's documentation uses *immutable* for a collection whose whole object graph can never change. A collection that only
refuses add, remove and replace is called *unmodifiable* (other libraries call that "shallowly immutable").
`List.of`, `Set.of`, `Map.of`, `List.copyOf` and `Stream.toList()` give unmodifiable collections. Combined with immutable
elements (such as records of strings and `BigDecimal`s) they are fully safe to share between threads.

## Comparable and Comparator

Sorted collections (`TreeSet`, `TreeMap`, `PriorityQueue`) and algorithms (`sort`, `binarySearch`, `max`, `min`) need to
know how to order elements. Java offers two ways to say that:

|          | `Comparable<T>`                                                          | `Comparator<T>`                                          |
|----------|--------------------------------------------------------------------------|----------------------------------------------------------|
| Package  | `java.lang`                                                              | `java.util`                                              |
| Method   | `int compareTo(T other)`                                                 | `int compare(T a, T b)`                                  |
| Defined  | Inside the class itself                                                  | Outside the class, as many as you like                   |
| Meaning  | The **natural order** of the type                                        | An ordering chosen by whoever uses the type              |
| Use when | There is one obvious default order (`String`, `BigDecimal`, `LocalDate`) | There are several orders, or you cannot change the class |

Both return a negative number, zero or a positive number. The ordering must be consistent: if `a < b` then `b > a`, and
`a < b` and `b < c` imply `a < c`. Never compute the result by subtraction (`a - b` can overflow); use
`Integer.compare`, `BigDecimal.compareTo` or the `Comparator.comparing...` factories.

```java
record Settlement(String id, BigDecimal amount) implements Comparable<Settlement> {
    @Override
    public int compareTo(Settlement other) {                             // the NATURAL order: by amount only
        return amount.compareTo(other.amount);
    }
}
```

```java
List<Settlement> batch = new ArrayList<>(List.of(
    new Settlement("S1", new BigDecimal("75.50")),
    new Settlement("S2", new BigDecimal("120.00")),
    new Settlement("S3", new BigDecimal("75.50"))));

Collections.sort(batch);                                             // natural order: compareTo
List<String> natural = batch.stream().map(Settlement::id).toList();

batch.sort(Comparator.comparing(Settlement::id).reversed());         // an ordering chosen by the caller
List<String> byIdDesc = batch.stream().map(Settlement::id).toList();

Comparator<Settlement> byAmountThenId =
    Comparator.comparing(Settlement::amount).thenComparing(Settlement::id);
batch.sort(byAmountThenId.reversed());
List<String> amountDesc = batch.stream().map(Settlement::id).toList();
```

```text
natural order:         [S1, S3, S2]
id descending:         [S3, S2, S1]
amount desc, id desc:  [S2, S3, S1]
```

```java
Set<Settlement> naturalSet = new TreeSet<>(batch);                   // uses compareTo
Set<Settlement> fullSet = new TreeSet<>(byAmountThenId);             // a Comparator that also uses the id
fullSet.addAll(batch);
boolean equalsSays = batch.get(1).equals(batch.get(2));
```

```java
List<String> withNull = new ArrayList<>(Arrays.asList("P2", null, "P1"));
String plain = attempt(() -> { new ArrayList<>(withNull).sort(null); return "sorted"; });
withNull.sort(Comparator.nullsFirst(Comparator.naturalOrder()));
String notComparable = attempt(() -> new TreeSet<Payment>().add(PAYMENTS.get(0)));
```

```text
TreeSet natural size:  2
TreeSet kept:          [S3, S2]
TreeSet(cmp) size:     3
equals() of S3, S1:    false
sort with null:        NullPointerException
nullsFirst:            [null, P1, P2]
TreeSet of Payment:    ClassCastException
```

**Explanation:**

1. `Collections.sort(list)` (and `new TreeSet<>()`) use the natural order, so the element type must implement `Comparable`.
   `Payment` does not, so putting it into a `TreeSet` throws `ClassCastException` on the first `add`.
2. A `Comparator` is passed in by the caller. `Comparator.comparing(...)` builds one from a key, `thenComparing` adds a
   tie-breaker, `reversed()` flips it, and `nullsFirst`/`nullsLast` wrap it so that `null` values can be sorted. Without
   them, a `null` in the list throws `NullPointerException`.
3. Sorting with a tie (`S1` and `S3` have the same amount) is stable: equal elements keep their relative order.
4. **Consistency with `equals`:** a sorted collection treats "compares as 0" as "the same element". The natural order
   above compares only the amount, so `S1` and `S3` are duplicates to a `TreeSet` (only the first one added is kept) even
   though `equals()` says they are different. Add the id to the comparison (or use a `Comparator` that does) when
   elements that differ must both be stored. `BigDecimal` has the same quirk: `120.0` and `120.00` compare as equal.
5. A `PriorityQueue` follows the same rules, but because it accepts duplicates it does not need the ordering to be
   consistent with `equals`.

## Sets

A `Set` has no duplicates and its order is not significant. It adds no methods to `Collection`, but its adding methods
promise uniqueness. Fraud review is a natural fit: an account is either flagged or it is not.

### Set Operations

```java
Set<String> flagged = new TreeSet<>(List.of("ACC-2", "ACC-3"));      // accounts under fraud review
Set<String> highValue = PAYMENTS.stream()
    .filter(p -> p.amount().compareTo(new BigDecimal("500")) >= 0)
    .map(Payment::account)
    .collect(Collectors.toCollection(TreeSet::new));

boolean added = flagged.add("ACC-2");                                // already present

Set<String> union = new TreeSet<>(flagged);
union.addAll(highValue);                                             // union
Set<String> both = new TreeSet<>(flagged);
both.retainAll(highValue);                                           // intersection
Set<String> onlyFlagged = new TreeSet<>(flagged);
onlyFlagged.removeAll(highValue);                                    // difference
```

```text
flagged:               [ACC-2, ACC-3]
high value:            [ACC-1, ACC-2]
add duplicate:         false
union:                 [ACC-1, ACC-2, ACC-3]
intersection:          [ACC-2]
difference:            [ACC-3]
```

**Explanation:**

1. `add` returns `false` for an element already present, so the return value tells you whether the set changed.
2. The mathematical operations map onto `Collection` methods, applied to a **copy**: `addAll` is the union, `retainAll`
   the intersection and `removeAll` the difference.
3. `TreeSet` is used in these excerpts so that the printed order is stable. A `HashSet` prints in an unspecified order that can
   change between runs and Java versions.

### HashSet, LinkedHashSet and EnumSet

`HashSet` is the default implementation: a hash table with O(1) `add`, `contains` and `remove`, and no order.
`LinkedHashSet` is a `HashSet` that also keeps a linked list through its elements, so iteration follows insertion order. It
is a `SequencedSet`, so it has `getFirst`, `getLast` and `reversed()`. `EnumSet` is a compact bit-based set for enum
constants and should always be used instead of a `HashSet` of enums.

```java
SequencedSet<String> seen = PAYMENTS.stream()
    .map(Payment::account)
    .collect(Collectors.toCollection(LinkedHashSet::new));           // first-seen order
```

```text
first-seen order:      [ACC-1, ACC-2, ACC-3]
reversed:              [ACC-3, ACC-2, ACC-1]
getFirst / getLast:    ACC-1 / ACC-3
```

```java
EnumSet<Channel> instant = EnumSet.of(Channel.CARD, Channel.ACH);
EnumSet<Channel> slow = EnumSet.complementOf(instant);
EnumSet<Channel> all = EnumSet.allOf(Channel.class);
```

```text
instant:               [CARD, ACH]
complementOf:          [WIRE]
allOf:                 [CARD, WIRE, ACH]
```

**Explanation:**

1. The accounts come out in the order in which they first appeared in the payments, and `reversed()` is a live view of the
   same set.
2. `EnumSet` always iterates in declaration order (`CARD`, `WIRE`, `ACH`). It offers factories such as `of`,
   `allOf`, `noneOf`, `range` and `complementOf`.
3. `CopyOnWriteArraySet` is the thread-safe choice when a set is small and read far more often than written.

### TreeSet and NavigableSet

A `NavigableSet` is an internally ordered `SequencedSet`: it keeps its elements sorted and can find the neighbors of any
value. `TreeSet` implements it with a balanced tree (O(log n) operations), and `ConcurrentSkipListSet` is the thread-safe
version. Sorted payment amounts make the idea concrete.

```java
NavigableSet<BigDecimal> amounts = PAYMENTS.stream()
    .map(Payment::amount)
    .collect(Collectors.toCollection(TreeSet::new));                 // sorted automatically
BigDecimal hundred = new BigDecimal("100");
BigDecimal thousand = new BigDecimal("1000");
```

```text
sorted:                [20.00, 75.50, 120.00, 310.25, 900.00, 5000.00]
first / last:          20.00 / 5000.00
```

```java
amounts.floor(hundred);                                              // greatest <= 100
amounts.ceiling(hundred);                                            // least >= 100
amounts.lower(new BigDecimal("120.00"));                             // strictly below
amounts.higher(new BigDecimal("120.00"));                            // strictly above
amounts.headSet(hundred);                                            // view: < 100
amounts.tailSet(new BigDecimal("900"), true);                        // view: >= 900
amounts.subSet(hundred, true, thousand, false);                      // view: 100 <= x < 1000
```

```text
floor(100):            75.50
ceiling(100):          120.00
lower(120.00):         75.50
higher(120.00):        310.25
headSet(100):          [20.00, 75.50]
tailSet(900, true):    [900.00, 5000.00]
subSet [100, 1000):    [120.00, 310.25, 900.00]
```

```text
 sorted amounts:   20.00   75.50   120.00   310.25   900.00   5000.00
                           ▲       ▲
                           │       └─ ceiling(100) = 120.00
                           └──────── floor(100)   = 75.50

 headSet(100)                    = [20.00, 75.50]
 subSet(100, true, 1000, false)  = [120.00, 310.25, 900.00]
 tailSet(900, true)              = [900.00, 5000.00]
```

```java
boolean addedScaleOne = amounts.add(new BigDecimal("120.0"));        // compareTo says equal to 120.00
```

```java
BigDecimal smallest = amounts.pollFirst();                           // remove and return the smallest
```

```text
add 120.0:             false
equals says:           false
pollFirst:             20.00
after poll:            [75.50, 120.00, 310.25, 900.00, 5000.00]
```

**Explanation:**

1. The navigation methods `floor`, `ceiling`, `lower` and `higher` return `null` when there is no match. `first`/`last`
   throw `NoSuchElementException` on an empty set, while `pollFirst`/`pollLast` remove and return the end element.
2. `headSet`, `tailSet` and `subSet` return **views** of a range of the set. Changes through a view write through to the
   set. `reversed()` (or `descendingSet()`) gives the set in the opposite order.
3. A sorted set decides equality with `compareTo` (or its `Comparator`), not with `equals()`. `120.0` and `120.00` are
   different `BigDecimal` objects but compare as equal, so the second one is rejected. Keep the ordering **consistent with
   equals** to avoid surprises, or use the same scale for every amount.

### Comparing Set Implementations

| Class                     | add       | contains  | next      | Notes                                         |
|---------------------------|-----------|-----------|-----------|-----------------------------------------------|
| `HashSet`                 | O(1)      | O(1)      | O(h/n)    | h = table capacity; no order                  |
| `LinkedHashSet`           | O(1)      | O(1)      | O(1)      | Insertion order; fastest iteration            |
| `EnumSet`                 | O(1)      | O(1)      | O(1)      | Enum constants only                           |
| `TreeSet`                 | O(log n)  | O(log n)  | O(log n)  | Sorted, not thread-safe                       |
| `ConcurrentSkipListSet`   | O(log n)  | O(log n)  | O(1)      | Sorted, thread-safe                           |
| `CopyOnWriteArraySet`     | O(n)      | O(n)      | O(1)      | Thread-safe, small and read-mostly sets       |

## Lists

A `List` keeps its elements in order, allows duplicates and adds access by position. It is the right type for a payment
history.

### Positional Access and Searching

```java
List<Integer> seq = new ArrayList<>(List.of(101, 102, 103));         // sequence numbers
seq.remove(1);                                                       // remove(int index)  -> removes 102
```

```java
seq.remove(Integer.valueOf(101));                                    // remove(Object)     -> removes 101
```

```text
remove(1):             [101, 103]
remove(Integer 101):   [103]
```

```java
List<Payment> history = new ArrayList<>(PAYMENTS);
Payment third = history.get(2);                                      // positional access
int where = history.indexOf(PAYMENTS.get(4));                        // search by equals()
history.add(0, PAYMENTS.get(3));                                     // insert: shifts the rest right
```

```text
get(2):                P3
indexOf(P5):           4
after add(0, P4):      [P4, P1, P2, P3, P4, P5, P6]
```

**Explanation:**

1. `remove(int index)` and `remove(Object o)` are different methods. With a `List<Integer>`, `remove(1)` removes the
   element at **index** 1, not the number 1. Use `Integer.valueOf(...)` to remove by value.
2. `get`, `set`, `add(index, e)`, `remove(index)`, `indexOf` and `lastIndexOf` are the positional operations. Inserting
   or removing near the front shifts the elements after it.
3. `List.of(...)` and `List.copyOf(...)` create unmodifiable lists.

### Sorting and Searching a List

```java
List<Payment> sorted = new ArrayList<>(PAYMENTS);
sorted.sort(Comparator.comparing(Payment::amount).reversed());       // largest first
```

```java
sorted.sort(Comparator.comparing(Payment::account)
                      .thenComparing(Payment::amount));              // account, then amount
```

```text
amount desc:           [P2, P6, P5, P1, P3, P4]
account, amount:       [P3, P1, P6, P5, P2, P4]
```

```java
List<BigDecimal> amounts = PAYMENTS.stream().map(Payment::amount).sorted().toList();
int found = Collections.binarySearch(amounts, new BigDecimal("310.25"));     // list MUST be sorted
int missing = Collections.binarySearch(amounts, new BigDecimal("100"));      // -(insertion point) - 1
Payment biggest = Collections.max(PAYMENTS, Comparator.comparing(Payment::amount));
```

```text
sorted amounts:        [20.00, 75.50, 120.00, 310.25, 900.00, 5000.00]
binarySearch 310.25:   3
binarySearch 100:      -3
max by amount:         P2
```

**Explanation:**

1. `List.sort` takes a `Comparator`. Build one with `Comparator.comparing`, chain tie-breakers with `thenComparing`, and
   flip it with `reversed()`.
2. `Collections.binarySearch` is fast (O(log n)) but **requires a sorted list**. On an unsorted list the result is
   undefined. A negative result means "not found": the value is `-(insertion point) - 1`, so `-3` means the element would be
   inserted at index 2.
3. `Collections.max` and `min` accept a `Comparator`, which is useful for domain objects such as `Payment`.

### Views and ListIterator

```java
List<Payment> page = history.subList(1, 3);                          // a view of positions 1 and 2
page.clear();                                                        // removes them from history
```

```java
ListIterator<Payment> li = history.listIterator(history.size());
List<String> backwards = new ArrayList<>();
while (li.hasPrevious()) {
    backwards.add(li.previous().id());                               // iterate in reverse
}
```

```text
history after clear:   [P1, P4, P5, P6]
backwards:             [P6, P5, P4, P1]
```

**Explanation:**

1. `subList(from, to)` is a live view. Clearing it removes that range from the original list, which is a short way to
   delete a block of elements.
2. A `ListIterator` can move in both directions and can also `add` and `set` while iterating.

### ArrayList, LinkedList and CopyOnWriteArrayList

| Class                  | get   | add   | contains | next  | Notes                                       |
|------------------------|-------|-------|----------|-------|---------------------------------------------|
| `ArrayList`            | O(1)  | O(1)* | O(n)     | O(1)  | *amortized; the default choice              |
| `LinkedList`           | O(n)  | O(1)  | O(n)     | O(1)  | Rarely the best choice, see below           |
| `CopyOnWriteArrayList` | O(1)  | O(n)  | O(n)     | O(1)  | Thread-safe; every write copies the array   |

**Explanation:**

1. **`ArrayList`** is a resizable array. When it is full it allocates a bigger array and copies the elements.
2. **`LinkedList`** looks attractive for insertions, but finding the position is O(n), every cell is a separate object
   and it has poor cache behavior. For queue-like use at the ends, `ArrayDeque` is faster. Prefer `ArrayList` or
   `ArrayDeque`.
3. **`CopyOnWriteArrayList`** suits lists that are read very often and written rarely (for example, a list of listeners).
   See [Thread Safety and Concurrent Collections](#thread-safety-and-concurrent-collections).
4. `Vector` and `Stack` are legacy classes with synchronized methods. Avoid them.

## Queues

A `Queue` is different in kind from sets, lists and maps. Those are usually *owned* by one object and are part of its
state. A queue is a channel: producers add at the **tail** and consumers remove from the **head**. It is the natural
model for work that is waiting to be processed, such as pending payments.

```text
 producers                                                        consumers
 offer(P6) ──▶  tail  [ P6 ][ P5 ][ P2 ]  head  ──▶ poll() / peek()
                       newest        oldest (next to be processed)
```

### Queue Methods

Each of the three queue operations comes in two flavors:

| Operation        | Throws an exception | Returns a special value    |
|------------------|---------------------|----------------------------|
| Add at the tail  | `add(e)`            | `offer(e)` (false if full) |
| Look at the head | `element()`         | `peek()` (null if empty)   |
| Remove the head  | `remove()`          | `poll()` (null if empty)   |

```java
Queue<Payment> pending = new ArrayDeque<>();
for (Payment p : PAYMENTS) {
    if (p.status() == Status.PENDING) {
        pending.offer(p);                                            // add at the tail
    }
}
Payment head = pending.peek();                                       // look at the head, do not remove
Payment next = pending.poll();                                       // remove the head
```

```java
Queue<Payment> empty = new ArrayDeque<>();
Payment viaPoll = empty.poll();                                      // null: "nothing there"
String viaRemove = attempt(empty::remove);                           // remove() throws instead
```

```text
peek:                  P2
poll:                  P2
remaining:             [P5, P6]
empty.poll():          null
empty.remove():        NoSuchElementException
```

**Explanation:**

1. `ArrayDeque` is the fastest general-purpose `Queue` when no thread safety is needed, and it is also a `Deque`.
2. Use the `offer`/`peek`/`poll` family when "empty" or "full" is an expected situation, and the exception family when it
   signals a bug. Because `poll` and `peek` return `null` for an empty queue, **do not put `null` into a queue**.
3. `queue.remove()` (no argument) is the queue operation. It is not the same method as `Collection.remove(Object)`.

### PriorityQueue

A `PriorityQueue` hands out elements according to an ordering, from the natural order or from a `Comparator`. A review team
wants the largest pending amount first.

```java
Queue<Payment> review = new PriorityQueue<>(Comparator.comparing(Payment::amount).reversed());
review.addAll(PAYMENTS.stream().filter(p -> p.status() == Status.PENDING).toList());
List<String> iterationOrder = review.stream().map(Payment::id).toList();   // heap order, NOT sorted
List<String> pollOrder = new ArrayList<>();
while (!review.isEmpty()) {
    pollOrder.add(review.poll().id());                               // always the largest amount
}
```

```text
iteration order:       [P2, P5, P6]
poll order:            [P2, P6, P5]
```

```text
 max-heap by amount                           array order (iteration):  [ P2, P5, P6 ]
            P2  5000.00                       poll() order:             P2, P6, P5
           /           \
   P5  310.25       P6  900.00
```

**Explanation:**

1. `PriorityQueue` is backed by a **heap**. Only the head is guaranteed to be the "smallest" (here: largest amount).
   Iterating or printing it does **not** give sorted order, but polling repeatedly does.
2. `offer` and `poll` cost O(log n), `peek` and `size` are O(1).
3. It is not thread-safe and does not block. Use `PriorityBlockingQueue` between threads.
4. Elements with equal priority come out in an arbitrary order.
5. Choose a `NavigableSet` instead when you must inspect or modify the waiting items, not only take the next one.

### Bounded and Blocking Queues

`BlockingQueue` (in `java.util.concurrent`) adds waiting: `put` blocks while the queue is full and `take` blocks while it is
empty. A bounded queue also limits how much work can pile up, which protects the system when producers are faster than
consumers.

```java
BlockingQueue<Payment> intake = new ArrayBlockingQueue<>(2);         // capacity 2
boolean first = intake.offer(PAYMENTS.get(0));
boolean second = intake.offer(PAYMENTS.get(1));
boolean third = intake.offer(PAYMENTS.get(2));                       // full: returns false
String viaAdd = attempt(() -> intake.add(PAYMENTS.get(2)));          // full: throws
```

```text
offer x3:              true, true, false
add when full:         IllegalStateException
remainingCapacity:     0
```

```java
BlockingQueue<Payment> channel = new ArrayBlockingQueue<>(2);
BigDecimal[] total = { BigDecimal.ZERO };

Thread producer = new Thread(() -> {
    try {
        for (Payment p : PAYMENTS) {
            channel.put(p);                                          // blocks while the queue is full
        }
    } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
    }
});
Thread consumer = new Thread(() -> {
    try {
        for (int i = 0; i < PAYMENTS.size(); i++) {
            total[0] = total[0].add(channel.take().amount());        // blocks while the queue is empty
        }
    } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
    }
});
producer.start();
consumer.start();
producer.join();
consumer.join();
```

```text
total consumed:        6425.75
```

```text
 producer thread                  ArrayBlockingQueue (capacity 2)                  consumer thread
 put(P1) ────────────────────────▶ [P1 ][P2 ] ─────────── take() ────────────────▶ sums the amounts
 put(P3)  blocks: queue is full     full                    take() blocks when the queue is empty
```

**Explanation:**

1. When the queue is full, `offer` returns `false`, `add` throws `IllegalStateException`, and `put` waits.
2. The consumer needs no extra synchronization: the queue handles the hand-off between threads. The final total
   (`6425.75`) is the same on every run.
3. The platform provides these blocking queues:

| Class                   | Ordering          | Bounded?      | Typical use                                       |
|-------------------------|-------------------|---------------|---------------------------------------------------|
| `LinkedBlockingQueue`   | FIFO              | Optional      | Work queue; better with many threads              |
| `ArrayBlockingQueue`    | FIFO              | Always        | Fixed-size buffer; no allocation per element      |
| `PriorityBlockingQueue` | Priority          | No            | Prioritized tasks between threads                 |
| `DelayQueue`            | By expiry time    | No            | Schedule an action for later                      |
| `SynchronousQueue`      | None (no storage) | Zero capacity | Direct hand-off from one thread to another        |
| `LinkedTransferQueue`   | FIFO              | No            | Producer can wait until a consumer takes the item |

### Comparing Queue Implementations

| Class                   | offer    | peek | poll     | size | Notes                                   |
|-------------------------|----------|------|----------|------|-----------------------------------------|
| `ArrayDeque`            | O(1)     | O(1) | O(1)     | O(1) | Fast FIFO, not thread-safe              |
| `PriorityQueue`         | O(log n) | O(1) | O(log n) | O(1) | Priority order, not thread-safe         |
| `ConcurrentLinkedQueue` | O(1)     | O(1) | O(1)     | O(n) | Thread-safe, wait-free, no blocking     |
| `ArrayBlockingQueue`    | O(1)     | O(1) | O(1)     | O(1) | Bounded blocking                        |
| `LinkedBlockingQueue`   | O(1)     | O(1) | O(1)     | O(1) | Blocking, optionally bounded            |
| `PriorityBlockingQueue` | O(log n) | O(1) | O(log n) | O(1) | Blocking priority                       |
| `DelayQueue`            | O(log n) | O(1) | O(log n) | O(1) | Elements become available after a delay |

Choose in this order: need thread safety? If not, `ArrayDeque` (FIFO) or `PriorityQueue`. If yes: need priority or delay
ordering? Then `PriorityBlockingQueue` or `DelayQueue`. Need blocking or a bound? Then `LinkedBlockingQueue` or
`ArrayBlockingQueue`. Otherwise `ConcurrentLinkedQueue`.

## Deques

A `Deque` (pronounced "deck") is a double-ended queue. It accepts and yields elements at **both** ends. Used from one end
only it is a stack (LIFO); used as `addLast`/`pollFirst` it is a FIFO queue. The ability to take from the tail is what makes
*work stealing* possible, where idle threads take tasks from the busy ones.

```text
        addFirst / offerFirst / push           addLast / offerLast
                    │                                │
                    ▼                                ▼
           first ─▶ [ P6 ][ P5 ][ P4 ] ◀─ last
                    ▲                                ▲
                    │                                │
        pollFirst / removeFirst / pop          pollLast / removeLast
        peekFirst / getFirst                   peekLast / getLast
```

```java
Deque<String> recent = new ArrayDeque<>();                           // last 3 payment ids, newest first
for (Payment p : PAYMENTS) {
    recent.addFirst(p.id());
    if (recent.size() > 3) {
        recent.removeLast();                                         // drop the oldest
    }
}
```

```java
Deque<String> undo = new ArrayDeque<>();                             // used as a stack (LIFO)
undo.push("P1");
undo.push("P2");
String last = undo.pop();                                            // most recent first
```

```text
recent:                [P6, P5, P4]
pop:                   P2
stack left:            [P1]
```

**Explanation:**

1. Each `Queue` method has an explicit `...First`/`...Last` twin: `peek` is `peekFirst`, `offer` is `offerLast`, `poll` is
   `pollFirst`. A `Deque` used as a queue is always FIFO.
2. `push`, `pop` and `peek` treat the **first** element as the top of a stack. The old `Stack` class is legacy: use
   `ArrayDeque` instead.
3. `ArrayDeque` (a circular array) is the best choice for both stacks and queues. `LinkedList` also implements `Deque`
   but is slower and allows `null`.
4. `LinkedBlockingDeque` is the blocking, thread-safe deque.

## Maps

A `Map` stores key-value entries. The keys form a `Set`, so a key appears once, and each key maps to one value. It is the
right type whenever the question is "what is the value for this key?", and the operations are designed to be fast.
`Map` is not a `Collection`, but it exposes collection views: `keySet()`, `values()` and `entrySet()`.

### Basic Operations

```java
Map<String, BigDecimal> volume = new HashMap<>();
for (Payment p : PAYMENTS) {
    volume.merge(p.account(), p.amount(), BigDecimal::add);          // insert, or combine with the old value
}
BigDecimal acc1 = volume.get("ACC-1");
BigDecimal unknown = volume.get("ACC-9");                            // null when the key is absent
BigDecimal safe = volume.getOrDefault("ACC-9", BigDecimal.ZERO);
BigDecimal previous = volume.put("ACC-3", new BigDecimal("25.00"));  // put returns the old value
```

```text
volume by account:     {ACC-1=1095.50, ACC-2=5310.25, ACC-3=25.00}
get ACC-1:             1095.50
get ACC-9:             null
getOrDefault:          0
put returned:          20.00
```

```java
volume.entrySet().removeIf(e -> e.getValue().compareTo(new BigDecimal("100")) < 0);
```

```java
List<String> lines = new ArrayList<>();
for (Map.Entry<String, BigDecimal> e : new TreeMap<>(volume).entrySet()) {
    lines.add(e.getKey() + " -> " + e.getValue());
}
```

```text
after removeIf:        {ACC-1=1095.50, ACC-2=5310.25}
entries:               [ACC-1 -> 1095.50, ACC-2 -> 5310.25]
```

**Explanation:**

1. `merge(key, value, function)` inserts the value for a new key, or combines it with the old value by applying the
   function. It replaces the "get, add, put" sequence.
2. `get` returns `null` for a missing key, so use `getOrDefault` when there is a sensible default. `put` returns the
   previous value (or `null`).
3. The views write through: removing from `entrySet()`, `keySet()` or `values()` removes the entries from the map.
4. Iterate with `entrySet()` when you need both key and value. Iterating `keySet()` and calling `get` repeats lookups.
5. `Map.entry(k, v)` and `Map.of(...)` create immutable entries and maps.

### Compound Operations

The compound methods combine a test with an action in one call. They are essential on concurrent maps, where a separate
check followed by a write can be interleaved with another thread (see the test-then-act problem in
[Thread Safety and Concurrent Collections](#thread-safety-and-concurrent-collections)). They are also convenient on
ordinary maps.

| Method                          | What it does                                                             |
|---------------------------------|--------------------------------------------------------------------------|
| `getOrDefault(k, d)`            | Value for `k`, or `d` if the key is absent                               |
| `putIfAbsent(k, v)`             | Stores `v` only if `k` has no value; returns the old value or `null`     |
| `computeIfAbsent(k, fn)`        | Computes and stores the value only when `k` is absent                    |
| `computeIfPresent(k, fn)`       | Recomputes the value only when `k` is present                            |
| `compute(k, fn)`                | Recomputes the value whether or not `k` is present                       |
| `merge(k, v, fn)`               | Stores `v`, or combines it with the existing value                       |

```java
Map<String, List<String>> byAccount = new TreeMap<>();
for (Payment p : PAYMENTS) {
    byAccount.computeIfAbsent(p.account(), k -> new ArrayList<>())   // create the list the first time
             .add(p.id());
}
```

```java
Map<String, BigDecimal> exposure = new TreeMap<>(Map.of("ACC-1", new BigDecimal("1095.50")));
exposure.compute("ACC-1", (k, v) -> v == null ? BigDecimal.ZERO : v.subtract(new BigDecimal("900.00")));
BigDecimal absent = exposure.putIfAbsent("ACC-4", BigDecimal.ZERO);  // null: the key was absent
```

```text
computeIfAbsent:       {ACC-1=[P1, P3, P6], ACC-2=[P2, P5], ACC-3=[P4]}
compute (reverse P6):  {ACC-1=195.50, ACC-4=0}
putIfAbsent returned:  null
```

**Explanation:**

1. `computeIfAbsent(k, k -> new ArrayList<>()).add(...)` is the standard way to build a map of lists ("multimap").
2. If the function passed to `compute` returns `null`, the entry is removed.

### HashMap, LinkedHashMap and EnumMap

`HashMap` is the default: a hash table with O(1) `get` and `put`, no order, and `null` keys and values allowed.
`LinkedHashMap` also keeps a linked list through its entries, so it iterates in insertion order, or in **access order** when
asked. `EnumMap` is an array indexed by enum constant and is always the best map for enum keys.

```java
Map<Status, Long> byStatus = PAYMENTS.stream()
    .collect(Collectors.groupingBy(Payment::status,
             () -> new EnumMap<>(Status.class),                      // array-backed, keys in enum order
             Collectors.counting()));
```

```text
count by status:       {PENDING=3, SETTLED=2, FAILED=1}
```

**Explanation:** `EnumMap` iterates in the order of the enum constants (`PENDING`, `SETTLED`, `FAILED`). The third
argument of `Collectors.groupingBy` chooses the map type, and the downstream collector decides what is stored in each group.

#### LinkedHashMap as a Cache

Payment APIs usually protect against duplicate requests with an idempotency key. A small cache of recent request ids can be
built by switching a `LinkedHashMap` to access order and overriding `removeEldestEntry`:

```java
static class IdempotencyCache<K, V> extends LinkedHashMap<K, V> {
    private final int capacity;

    IdempotencyCache(int capacity) {
        super(16, 0.75f, true);                                          // true = access order, not insertion order
        this.capacity = capacity;
    }

    @Override
    protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
        return size() > capacity;                                        // evict the least recently used
    }
}
```

```java
IdempotencyCache<String, String> cache = new IdempotencyCache<>(3);
cache.put("req-1", "P1");
cache.put("req-2", "P2");
cache.put("req-3", "P3");
List<String> afterPuts = List.copyOf(cache.keySet());
cache.get("req-1");                                                  // a read refreshes req-1
List<String> afterGet = List.copyOf(cache.keySet());
cache.put("req-4", "P4");                                            // over capacity: eldest is evicted
```

```text
after 3 puts:          [req-1, req-2, req-3]
after get(req-1):      [req-2, req-3, req-1]
after put(req-4):      [req-3, req-1, req-4]
firstEntry:            req-3=P3
reversed keys:         [req-4, req-1, req-3]
```

```text
 access order (eldest ──▶ newest)
 after 3 puts          req-1  req-2  req-3
 get(req-1)            req-2  req-3  req-1        reading moves an entry to the newest end
 put(req-4)            req-2  req-3  req-1  req-4 ──▶ size 4 > 3, remove the eldest (req-2)
 result                req-3  req-1  req-4
```

**Explanation:**

1. The `true` argument of the constructor selects access order. Without it, the map keeps insertion order.
2. `removeEldestEntry` is called after every insertion. Returning `true` removes the eldest entry, which here is the least
   recently used one.
3. `LinkedHashMap` is a `SequencedMap` (Java 21): `firstEntry()`, `lastEntry()`, `pollFirstEntry()`, `putFirst`,
   `putLast` and `reversed()` are available.

#### Other Special-Purpose Maps

| Class                  | Special behavior                                                                          |
|------------------------|-------------------------------------------------------------------------------------------|
| `IdentityHashMap`      | Compares keys with `==` instead of `equals()`. Useful for graph traversals                |
| `WeakHashMap`          | Entries disappear when the key is no longer referenced anywhere else. Useful for caches   |
| `EnumMap`              | Keys are enum constants. Array-backed, compact and fast                                   |

### How HashMap Works

`HashMap` keeps an array of **buckets** (the table). A key picks its bucket from its hash code, and `equals()` finds the
right entry inside it.

```text
 put("ACC-1", value)
   1. h = key.hashCode();  h = h ^ (h >>> 16)          spread the high bits into the low bits
   2. index = h & (table.length - 1)                   table length is always a power of two
   3. bucket empty?  ── yes ─▶ store the new entry
                     └─ no  ─▶ walk the bucket: equals() true → replace the value, else append a node
   4. bucket reached 8 nodes?   table < 64 buckets ─▶ resize instead
                                table ≥ 64 buckets ─▶ turn the bucket into a tree
   5. size > capacity × 0.75?  ─▶ resize: double the table and redistribute the entries

 the table (16 buckets, illustrative)
   bucket  4:  ACC-3
   bucket  5:  ACC-2
   bucket  6:  ACC-1 ─▶ ... ─▶ ...        a few colliding keys form a linked list
   bucket  9:  ( red-black tree )          8 or more colliding keys, table of at least 64 buckets
```

```java
static int spread(Object key) {
    int h = key.hashCode();
    return h ^ (h >>> 16);                                               // mix the high bits into the low bits
}

static int bucket(Object key, int tableSize) {
    return spread(key) & (tableSize - 1);                                // tableSize is always a power of two
}
```

```java
String[] keys = { "ACC-1", "ACC-2", "ACC-3", "P1", "P2" };
List<String> moves = new ArrayList<>();
boolean stayOrMoveByOldCapacity = true;
for (String k : keys) {
    int before = bucket(k, 16);                                      // table with 16 buckets
    int after = bucket(k, 32);                                       // same key after one resize
    stayOrMoveByOldCapacity &= (after == before || after == before + 16);
    moves.add(k + ": " + before + " -> " + after);
}
```

```text
ACC-1:                 6 -> 22
ACC-2:                 5 -> 21
ACC-3:                 4 -> 20
P1:                    1 -> 1
P2:                    2 -> 2
stay or move +16:      true
```

```java
List<String> thresholds = new ArrayList<>();
for (int capacity = 16; capacity <= 64; capacity *= 2) {
    thresholds.add(capacity + " buckets: resize after " + (int) (capacity * 0.75f) + " entries");
}
Map<String, Integer> presized = HashMap.newHashMap(100);             // Java 19+: room for 100 entries, no resize
```

```text
16 buckets:            resize after 12 entries
32 buckets:            resize after 24 entries
64 buckets:            resize after 48 entries
presized map:          0 entries so far
```

**Explanation:**

1. **Hashing.** The map computes the bucket exactly as `bucket(...)` does (the code is the JDK's own formula). Mixing
   `h >>> 16` into the hash lets the high bits influence the index, because only the low bits survive the `& (n - 1)`.
2. **Capacity and load factor.** The default is 16 buckets and a load factor of 0.75. When the number of entries exceeds
   `capacity × 0.75` (so, on the 13th entry for 16 buckets), the table **resizes** to double the size. The table itself is
   created lazily on the first `put`.
3. **Resizing and rehashing.** Because the size is a power of two and doubles each time, a key either **stays** in its
   bucket or moves by exactly the old capacity (`6 -> 22` above). The map does not recompute any hash code. Resizing costs
   O(n), which is why a map you know will be large should be **presized**: `HashMap.newHashMap(expectedEntries)`
   (Java 19+) computes the right capacity for you.
4. **Collisions and treeification.** Keys that land in the same bucket form a linked list. Since Java 8, once a bucket
   reaches 8 nodes and the table has at least 64 buckets, that bucket is converted into a **red-black tree**, so worst-case
   lookup becomes O(log n) instead of O(n). If the table is still smaller than 64 buckets, the map resizes instead. A tree
   shrinks back to a list at 6 nodes or fewer. Tree nodes are ordered by hash code first and, when keys are `Comparable`,
   by `compareTo`, which is one more reason to use well-behaved keys such as strings and records of strings.
5. **Why `hashCode` quality matters.** If many keys share a hash code, lookups degrade from O(1) towards a list or tree
   search. A good `hashCode` spreads keys evenly, and a record generates a reasonable one from its components.
6. `HashMap` allows one `null` key (always bucket 0) and any number of `null` values. It is not thread-safe: concurrent
   writes can lose updates or corrupt the table.

### TreeMap and NavigableMap

A `NavigableMap` keeps its keys sorted and can find the entries next to a target key. `TreeMap` implements it and
`ConcurrentSkipListMap` is the thread-safe version. Fee tiers are a perfect example: the tier of an amount is the entry with
the greatest threshold that does not exceed it.

```java
NavigableMap<BigDecimal, String> feeTier = new TreeMap<>();
feeTier.put(new BigDecimal("0"), "FREE");
feeTier.put(new BigDecimal("100"), "STANDARD");
feeTier.put(new BigDecimal("1000"), "PREMIUM");

Map<String, String> tierOf = new TreeMap<>();
for (Payment p : PAYMENTS) {
    tierOf.put(p.id(), feeTier.floorEntry(p.amount()).getValue());   // greatest threshold <= amount
}
```

```text
fee tier per payment:  {P1=STANDARD, P2=PREMIUM, P3=FREE, P4=FREE, P5=STANDARD, P6=STANDARD}
ceilingKey(500):       1000
headMap(1000):         {0=FREE, 100=STANDARD}
descendingMap:         {1000=PREMIUM, 100=STANDARD, 0=FREE}
```

```text
 thresholds (keys)    0 ─────────────── 100 ─────────────── 1000 ────────────────▶
 tier (values)             FREE              STANDARD              PREMIUM

 75.50   ─▶ floorEntry = 0    ─▶ FREE
 310.25  ─▶ floorEntry = 100  ─▶ STANDARD
 5000.00 ─▶ floorEntry = 1000 ─▶ PREMIUM
```

**Explanation:**

1. `floorEntry`, `ceilingEntry`, `lowerEntry` and `higherEntry` (and the `...Key` versions) find neighbors, and return `null`
   when none exists.
2. `headMap`, `tailMap` and `subMap` are range **views**, and `descendingMap()` is the reversed view.
3. Like `TreeSet`, a `TreeMap` compares keys with `compareTo` or a `Comparator`, not with `equals()`.

### ConcurrentHashMap

`ConcurrentHashMap` is the standard thread-safe map. It divides its internal locking so that many threads can read and write
at the same time, and it provides the compound methods as **atomic** operations.

```java
ConcurrentMap<String, BigDecimal> totals = new ConcurrentHashMap<>();
ExecutorService pool = Executors.newFixedThreadPool(4);
for (int t = 0; t < 4; t++) {
    pool.submit(() -> PAYMENTS.forEach(
        p -> totals.merge(p.account(), p.amount(), BigDecimal::add)));   // atomic read-modify-write
}
pool.shutdown();
pool.awaitTermination(5, TimeUnit.SECONDS);
```

```text
totals (4 threads):    {ACC-1=4382.00, ACC-2=21241.00, ACC-3=80.00}
```

**Explanation:** Four threads post every payment into the same map and no update is lost, because `merge` is atomic. With a
plain `get` followed by `put`, two threads could read the same old total and one of the updates would disappear.

```java
Map<String, Integer> hash = new HashMap<>();
hash.put(null, 1);                                                   // HashMap allows one null key
hash.put("ACC-1", null);                                             // ... and null values
ConcurrentMap<String, Integer> chm = new ConcurrentHashMap<>();
String nullValue = attempt(() -> chm.put("ACC-1", null));
String nullKey = attempt(() -> chm.put(null, 1));
```

```text
HashMap size:          2
CHM null value:        NullPointerException
CHM null key:          NullPointerException
```

**How it works (Java 8 and later):**

1. The table is an array of buckets, as in `HashMap`. **Reads take no lock** (they use volatile reads), so `get` never
   blocks.
2. To insert into an **empty** bucket the thread uses a single compare-and-swap, with no lock at all. For a bucket that
   already has entries, the thread locks **only the first node of that bucket**, so writers to different buckets never
   block each other. (Before Java 8 the map used a fixed number of locked segments.)
3. Resizing is shared: several threads help to move the entries to the new table while others keep working.
4. Long buckets become trees, as in `HashMap`.
5. `size()` is a sum of several counters and is only an estimate while other threads are updating. The iterators are weakly
   consistent (see [Fail-Fast vs Fail-Safe](#fail-fast-vs-fail-safe)).
6. **`null` keys and values are rejected.** If `get` returned `null`, you could not tell "absent" from "present with a
   `null` value", and that ambiguity cannot be resolved safely when other threads are changing the map. A `HashMap`
   accepts both, as shown above.
7. The functions passed to `compute`, `computeIfAbsent` and `merge` run while the bucket is locked: keep them short, and do
   not change the map from inside them.

### Comparing Map Implementations

| Class                    | put      | get      | containsKey | next     | Notes                                  |
|--------------------------|----------|----------|-------------|----------|----------------------------------------|
| `HashMap`                | O(1)     | O(1)     | O(1)        | O(h/n)   | h = table capacity                     |
| `LinkedHashMap`          | O(1)     | O(1)     | O(1)        | O(1)     | Insertion or access order              |
| `IdentityHashMap`        | O(1)     | O(1)     | O(1)        | O(h/n)   | `==` comparison                        |
| `EnumMap`                | O(1)     | O(1)     | O(1)        | O(1)     | Enum keys only                         |
| `TreeMap`                | O(log n) | O(log n) | O(log n)    | O(log n) | Sorted keys                            |
| `ConcurrentHashMap`      | O(1)     | O(1)     | O(1)        | O(h/n)   | Thread-safe                            |
| `ConcurrentSkipListMap`  | O(log n) | O(log n) | O(log n)    | O(1)     | Thread-safe and sorted                 |

## Sequenced Collections

Several collections have a defined **encounter order**: `List`, `Deque`, `LinkedHashSet`, `TreeSet`, `LinkedHashMap` and
`TreeMap`. Unlike a `Queue`, they can be walked in either direction. The order can be *external* (the order in which
elements were added) or *internal* (decided by the values, as in `TreeSet`). Java 21 added interfaces that give all of them the
same first/last operations and a reversed view.

```text
 SequencedCollection        addFirst  addLast  getFirst  getLast  removeFirst  removeLast  reversed()
   ├─ List                  (externally ordered)
   ├─ Deque                 (externally ordered)
   └─ SequencedSet          LinkedHashSet (external)  ·  NavigableSet / TreeSet (internal)
 SequencedMap               firstEntry  lastEntry  pollFirstEntry  pollLastEntry  putFirst  putLast  reversed()
   └─ NavigableMap          TreeMap (internal)  ·  LinkedHashMap is a SequencedMap (external)
```

```java
List<String> ids = new ArrayList<>(List.of("P1", "P2", "P3"));
ids.addFirst("P0");                                                  // Java 21
String first = ids.getFirst();
String last = ids.removeLast();
List<String> reversedView = ids.reversed();                          // a view, not a copy
```

```text
addFirst, removeLast:  [P0, P1, P2]
first / removed last:  P0 / P3
reversed view:         [P2, P1, P0]
ids after view change: [P0, P1]
```

```java
reversedView.removeFirst();                                          // first of the view = last of ids
```

**Explanation:**

1. Calling `getFirst()` or `removeLast()` on an empty collection throws `NoSuchElementException`.
2. `reversed()` returns a **view**, not a copy. Changes made through the view write through to the original collection.
   Whether later changes to the original show up in the view depends on the implementation.
3. For internally ordered collections, `addFirst` and `addLast` throw `UnsupportedOperationException`, because the
   position is decided by the value.
4. `reversed()` replaces the older `descendingSet()` and `descendingMap()` and works on every sequenced type.

## The Collections Class

`java.util.Collections` is a class of static methods: algorithms that work on any collection, and factories and wrappers.
(Do not confuse it with the `Collection` interface.)

```java
List<String> ids = new ArrayList<>(List.of("P1", "P2", "P3", "P4"));
Collections.reverse(ids);
List<String> afterReverse = new ArrayList<>(ids);
Collections.rotate(ids, 1);                                          // last element moves to the front
List<String> afterRotate = new ArrayList<>(ids);
Collections.swap(ids, 0, 3);
List<String> retries = Collections.nCopies(3, "RETRY");              // immutable
int pendingCount = Collections.frequency(
    PAYMENTS.stream().map(Payment::status).toList(), Status.PENDING);
boolean disjoint = Collections.disjoint(List.of("ACC-1"), List.of("ACC-2", "ACC-3"));
```

```text
reverse:               [P4, P3, P2, P1]
rotate(1):             [P1, P4, P3, P2]
swap(0, 3):            [P2, P4, P3, P1]
nCopies:               [RETRY, RETRY, RETRY]
frequency PENDING:     3
disjoint:              true
```

**Explanation:**

1. **Reordering lists:** `reverse`, `rotate`, `swap`, `shuffle` and `sort`.
2. **Finding values:** `min`, `max`, `frequency`, `binarySearch`, `indexOfSubList`, `disjoint`.
3. **Factories:** `emptyList()`, `singletonList(x)`, `nCopies(n, x)`. In new code, prefer `List.of()` and `Map.of()`.
4. **Wrappers:** `unmodifiableXxx` (read-only view), `synchronizedXxx` (every method locked) and `checkedXxx` (checks the
   element type at run time).
5. A synchronized wrapper makes each method thread-safe, but a sequence of calls such as "check, then act" still needs an
   external lock. See the next section.

## Thread Safety and Concurrent Collections

Most collections are not thread-safe. If two threads change one collection at the same time, they can corrupt it (a *race
condition*). The framework offers three generations of answers:

| Generation           | Classes                                  | How                             | Cost                                                  |
|----------------------|------------------------------------------|---------------------------------|-------------------------------------------------------|
| Legacy (JDK 1.0)     | `Vector`, `Hashtable`, `Stack`           | Every method synchronized       | Slow for everyone; **avoid**                          |
| Wrappers (JDK 1.2)   | `Collections.synchronizedList(...)` etc. | Each call locks the wrapper     | One thread at a time; still needs client-side locking |
| Concurrent (Java 5+) | `java.util.concurrent` classes           | Copy-on-write, CAS, split locks | Scales best; **preferred**                            |

**Test-then-act** is the classic bug. With a synchronized collection, `if (!list.isEmpty()) list.removeFirst();` can fail
because another thread may empty the list between the two calls. The test and the action must be one atomic step: lock
the collection yourself (`synchronized (list) { ... }`), or use a concurrent collection that offers a single atomic method
(such as `putIfAbsent` or `merge`).

The concurrent collections use these mechanisms:

| Mechanism        | Idea                                                                     | Examples                                                         |
|------------------|--------------------------------------------------------------------------|------------------------------------------------------------------|
| Copy-on-write    | Every change creates a new array; readers never lock                     | `CopyOnWriteArrayList`, `CopyOnWriteArraySet`                    |
| Compare-and-swap | Compute on a local copy, then install the result only if nothing changed | `ConcurrentLinkedQueue`, `ConcurrentSkipListMap`                 |
| Locks            | Split the structure so that separate parts have separate locks           | `ConcurrentHashMap`, `LinkedBlockingQueue` (head and tail locks) |

Iterators follow the same policies:

| Iterator policy                 | Used by                              | Behavior                                                      |
|---------------------------------|--------------------------------------|---------------------------------------------------------------|
| Fail-fast                       | `ArrayList`, `HashMap`, ...          | Throws `ConcurrentModificationException` on structural change |
| Snapshot ("fail-safe")          | Copy-on-write collections            | Sees the contents at the moment it was created; never fails   |
| Weakly consistent ("fail-safe") | `ConcurrentHashMap`, skip lists, ... | May or may not show changes made after creation; never fails  |

```java
List<String> watchers = new CopyOnWriteArrayList<>(List.of("fraud", "audit"));
List<String> notified = new ArrayList<>();
for (String w : watchers) {                                          // the iterator sees a snapshot
    notified.add(w);
    if (w.equals("fraud")) {
        watchers.add("risk");                                        // no ConcurrentModificationException
    }
}
```

```text
iterated:              [fraud, audit]
list afterwards:       [fraud, audit, risk]
```

**Explanation:** The loop adds an element while iterating, and no exception occurs because the iterator works on a snapshot
array. The new element (`risk`) is in the list afterwards, but not in this iteration. Copy-on-write is ideal for
rarely-changed data that is read often, such as a list of subscribers to payment events. Use it only if reads greatly
outnumber writes, because every write copies the whole array.

## Ownership, Immutability and Records

A collection is mutable by design, and the interfaces expose both read and write operations. If a class hands out the
reference to its internal collection, any caller can change its state and break the class's invariants. A `Ledger` should
decide who may change it.

```java
static class Ledger {
    private final List<Payment> entries = new ArrayList<>();

    void post(Payment p) { entries.add(p); }                             // the only way to change the ledger

    List<Payment> entries() { return Collections.unmodifiableList(entries); }   // live, read-only view
    List<Payment> snapshot() { return List.copyOf(entries); }                   // independent copy
}
```

```java
Ledger ledger = new Ledger();
ledger.post(PAYMENTS.get(0));
ledger.post(PAYMENTS.get(1));
List<Payment> view = ledger.entries();
List<Payment> snap = ledger.snapshot();
ledger.post(PAYMENTS.get(2));
```

```text
view size:             3
snapshot size:         2
view.add:              UnsupportedOperationException
List.of with null:     NullPointerException
toList().add:          UnsupportedOperationException
```

**Explanation:**

1. **Do not expose a mutable field.** Return an unmodifiable view when callers should see live data, or `List.copyOf` when
   they need a stable snapshot. Provide explicit methods (`post`) for the changes you allow.
2. An unmodifiable view protects the **collection**, not the objects inside it. The elements should be immutable too, which
   is natural for records.
3. `List.of`, `Set.of` and `Map.of` reject `null`. A list made by `Stream.toList()` is unmodifiable (but allows `null`).
4. Immutable collections are thread-safe, are easy to reason about, and can be more compact.

### Records as Composite Keys

A record with immutable components is an ideal key or element: `equals()` and `hashCode()` are generated consistently, and
the fields cannot change while the object is inside the collection. A record can also replace "parallel lists" (one list of
ids and another list of amounts), which fall out of step as soon as one changes.

```java
record AccountStatus(String account, Status status) {}
```

```java
Map<AccountStatus, Integer> counts = new HashMap<>();
for (Payment p : PAYMENTS) {
    counts.merge(new AccountStatus(p.account(), p.status()), 1, Integer::sum);
}
Integer settled = counts.get(new AccountStatus("ACC-1", Status.SETTLED));
Integer pending = counts.get(new AccountStatus("ACC-2", Status.PENDING));
Integer none = counts.get(new AccountStatus("ACC-3", Status.SETTLED));
```

```text
ACC-1 SETTLED:         2
ACC-2 PENDING:         2
ACC-3 SETTLED:         null
distinct keys:         4
```

**Explanation:** The pair `(account, status)` is one key. `ACC-1` has two settled payments, `ACC-2` has two pending ones,
and a combination that never occurred returns `null`. A record is also a safe `TreeMap` key if it implements `Comparable`.

## Quick Reference

**The interfaces**

| Interface      | Duplicates          | Order                              | Use it for                             |
|----------------|---------------------|------------------------------------|----------------------------------------|
| `Set`          | No                  | None                               | Membership, uniqueness                 |
| `SequencedSet` | No                  | Defined (insertion or sorted)      | Unique elements with first/last access |
| `NavigableSet` | No                  | Sorted                             | Range and nearest-value queries        |
| `List`         | Yes                 | Defined, by position               | Ordered sequences, history             |
| `Queue`        | Yes                 | Head to tail (FIFO or by priority) | Work waiting to be processed           |
| `Deque`        | Yes                 | Both ends                          | Stacks, queues, sliding windows        |
| `Map`          | Values yes, keys no | None                               | Lookup by key                          |
| `SequencedMap` | Values yes, keys no | Defined                            | Lookup plus order (caches)             |
| `NavigableMap` | Values yes, keys no | Sorted by key                      | Range and nearest-key queries          |

**Which implementation?**

| Need                                      | Choose                                          |
|-------------------------------------------|-------------------------------------------------|
| General list                              | `ArrayList`                                     |
| Many reads, few writes, several threads   | `CopyOnWriteArrayList`                          |
| General set                               | `HashSet`                                       |
| Set that remembers insertion order        | `LinkedHashSet`                                 |
| Sorted set                                | `TreeSet` (`ConcurrentSkipListSet`)             |
| Set of enum constants                     | `EnumSet`                                       |
| General map                               | `HashMap`                                       |
| Map with insertion or access order, cache | `LinkedHashMap`                                 |
| Sorted map, nearest-key search            | `TreeMap` (`ConcurrentSkipListMap`)             |
| Several orderings of the same type        | `Comparator` (and `Comparable` for the default) |
| Map with enum keys                        | `EnumMap`                                       |
| Map shared between threads                | `ConcurrentHashMap`                             |
| FIFO queue or stack                       | `ArrayDeque`                                    |
| Priority queue                            | `PriorityQueue`                                 |
| Hand work between threads                 | `ArrayBlockingQueue` or `LinkedBlockingQueue`   |

**Important methods**

| Purpose          | Methods                                                                                            |
|------------------|----------------------------------------------------------------------------------------------------|
| Collection       | `add`, `addAll`, `remove`, `removeAll`, `retainAll`, `removeIf`, `contains`, `size`, `stream`      |
| List             | `get`, `set`, `add(i, e)`, `remove(i)`, `indexOf`, `subList`, `sort`, `listIterator`               |
| Queue            | `offer`/`add`, `peek`/`element`, `poll`/`remove`                                                   |
| Deque            | `addFirst`, `addLast`, `pollFirst`, `pollLast`, `push`, `pop`                                      |
| BlockingQueue    | `put`, `take`, `offer(e, timeout, unit)`, `poll(timeout, unit)`                                    |
| NavigableSet/Map | `floor`, `ceiling`, `lower`, `higher`, `headSet`/`headMap`, `tailSet`/`tailMap`, `subSet`/`subMap` |
| Map              | `get`, `put`, `getOrDefault`, `putIfAbsent`, `computeIfAbsent`, `compute`, `merge`, `entrySet`     |
| Sequenced (21)   | `getFirst`, `getLast`, `addFirst`, `addLast`, `removeFirst`, `removeLast`, `reversed`              |
| Collections      | `sort`, `binarySearch`, `reverse`, `rotate`, `swap`, `max`, `min`, `frequency`, `unmodifiableList` |

**Common mistakes**

1. Overriding `equals()` without `hashCode()`, so hashed collections cannot find the element.
2. Changing a key (or a sorted element) after it was stored in a `HashMap`, `HashSet` or `TreeSet`.
3. Removing from a collection inside a for-each loop instead of using `iterator.remove()` or `removeIf`.
4. Confusing `remove(int index)` with `remove(Object)` on a `List<Integer>`.
5. Calling `Collections.binarySearch` on a list that is not sorted.
6. Using `get` followed by `put` on a shared map instead of `merge`, `compute` or `putIfAbsent`.
7. Putting `null` into a queue, where `null` means "empty" for `poll` and `peek`.
8. Expecting `PriorityQueue` iteration or `toString()` to be sorted. Only `poll()` follows the priority.
9. Returning a mutable internal collection from a method, instead of an unmodifiable view or a copy.
10. Assuming `Arrays.asList`, `List.of` or `unmodifiableList` all behave alike. The first is fixed-size but writable, the
    second is fully unmodifiable, and the third is a read-only *view* of a list that can still change.
11. Using `LinkedList`, `Vector`, `Stack` or `Hashtable` out of habit. Prefer `ArrayList`, `ArrayDeque` and the concurrent
    collections.
12. Storing money in `double`. Use `BigDecimal` or integer cents.
13. Using a `TreeSet` of `BigDecimal` and expecting `120.0` and `120.00` to be different elements.
14. Choosing a class by Big-O alone. Measure the real use case.
15. Writing a `compareTo` that is not consistent with `equals`, so a `TreeSet` or `TreeMap` silently drops elements that are
    "equal" only by the comparison.
16. Computing a comparison by subtraction (`a - b`), which overflows. Use `Integer.compare` or `Comparator.comparing`.
17. Sorting a list that may contain `null` without `Comparator.nullsFirst` or `nullsLast`.
18. Putting `null` keys or values into a `ConcurrentHashMap` or `Hashtable`.
19. Growing a huge `HashMap` one entry at a time instead of presizing it with `HashMap.newHashMap(n)`.
20. Relying on a "fail-safe" iterator to show every change. It may show none or only some.