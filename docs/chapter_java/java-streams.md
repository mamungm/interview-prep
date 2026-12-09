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

# Java Streams

A `Stream` in Java (Java 8+) is a sequence of elements that supports declarative, pipeline-style processing. Instead of
writing loops that say *how* to process data, you describe *what* you want: filter, transform, sort, group, or
summarize.

Key characteristics:

1. A stream does not store data. It carries elements from a source (a collection, an array, a generator) through a
   pipeline.
2. A stream never modifies its source.
3. Intermediate operations are `lazy`. Nothing runs until a terminal operation is called.
4. A stream can be consumed only once.

Every stream pipeline has three parts:

```text
source  ->  intermediate operations (lazy)  ->  terminal operation (starts the work)
```

All examples in this document use one scenario: a small bookstore. Each section shows a short excerpt that uses the
shared `BOOKS` list defined below. The complete program is a single `BookStoreStreams.java` file and runs with
`java BookStoreStreams.java` (Java 17+).

## The Bookstore Data

```java
record Book(String title, String author, String genre, double price,
            int stock, List<String> tags) {}

static final List<Book> BOOKS = List.of(
    new Book("Clean Code",      "Martin",  "Tech",    40.0, 5, List.of("java", "design")),
    new Book("Effective Java",  "Bloch",   "Tech",    55.0, 3, List.of("java")),
    new Book("Dune",            "Herbert", "Fiction", 20.0, 0, List.of("scifi", "classic")),
    new Book("Emma",            "Austen",  "Fiction", 12.0, 8, List.of("classic")),
    new Book("Sapiens",         "Harari",  "History", 25.0, 4, List.of("bestseller")),
    new Book("Refactoring",     "Fowler",  "Tech",    50.0, 2, List.of("design"))
);
```

**Explanation:** `Book` is a `record` (an immutable data class), so `b.price()` and `b.title()` are generated accessors.
The list has six books across three genres: Tech (3), Fiction (2) and History (1). `Dune` is out of stock. The tables
and outputs below are all based on this data.

## Creating Streams

The first step of every pipeline is choosing a source.

```java
BOOKS.stream().count();                                  // from a collection
Arrays.stream(new String[]{"Dune", "Emma"});             // from an array
Stream.of("Tech", "Fiction");                            // from values
Stream.empty();                                          // no elements
Stream.ofNullable(null);                                 // 0 elements instead of a NullPointerException
Stream.<String>builder().add("Dune").add("Emma").build();
Stream.concat(Stream.of("Dune"), Stream.of("Emma"));     // join two streams

// Infinite streams: always cut them with limit() or a condition
Stream.iterate(1001, id -> id + 1).limit(3);             // 1001, 1002, 1003
Stream.iterate(1, n -> n <= 16, n -> n * 2);             // with a stop condition
Stream.generate(() -> "bookmark").limit(2);

// Other sources
IntStream.range(1, 4);                                   // 1, 2, 3
IntStream.rangeClosed(1, 4);                             // 1, 2, 3, 4
"Dune".chars();                                          // characters as ints
Pattern.compile(",").splitAsStream("a,b,c");
new BufferedReader(new StringReader("Dune\nEmma")).lines();
new Random(42).ints(3, 1, 10);                           // 3 random ints in [1, 10)
Map.of("Dune", 20).entrySet().stream();
```

```text
collection.stream:     6
Arrays.stream:         [Dune, Emma]
Stream.of:             [Tech, Fiction]
Stream.empty:          0
Stream.ofNullable:     0
Stream.builder:        [Dune, Emma]
Stream.concat:         [Dune, Emma]
iterate (order ids):   [1001, 1002, 1003]
iterate with stop:     [1, 2, 4, 8, 16]
generate:              [bookmark, bookmark]
IntStream.range:       [1, 2, 3]
rangeClosed:           [1, 2, 3, 4]
String.chars:          [D, u, n, e]
regex split:           [a, b, c]
reader lines:          [Dune, Emma]
random ints:           [9, 4, 1]
map entries:           [Dune=20]
```

**Explanation:**

1. `collection.stream()` is by far the most common source. Arrays, `Stream.of`, files, regular expressions and
   random generators are the others.
2. `Stream.iterate` and `Stream.generate` create `infinite` streams. They are safe only because a `limit()` or a stop
   condition ends them.
3. `range` excludes the upper bound while `rangeClosed` includes it.
4. `new Random(42)` uses a fixed seed, so the same numbers appear on every run.

## Filtering and Slicing

These operations decide *which* elements continue through the pipeline.

```java
BOOKS.stream().filter(b -> b.stock() > 0);                       // keep matching elements
BOOKS.stream().map(Book::genre).distinct();                      // remove duplicates
BOOKS.stream().limit(2);                                         // first 2
BOOKS.stream().skip(4);                                          // everything after the first 4
BOOKS.stream().skip(2).limit(2);                                 // paging: page 2, size 2

BOOKS.stream().takeWhile(b -> b.genre().equals("Tech"));         // stop at the first failure
BOOKS.stream().dropWhile(b -> b.genre().equals("Tech"));         // discard until the first failure
```

```text
filter (in stock):     [Clean Code, Effective Java, Emma, Sapiens, Refactoring]
distinct (genres):     [Tech, Fiction, History]
limit (first 2):       [Clean Code, Effective Java]
skip (after 4):        [Sapiens, Refactoring]
page 2, size 2:        [Dune, Emma]
takeWhile Tech:        [Clean Code, Effective Java]
dropWhile Tech:        [Dune, Emma, Sapiens, Refactoring]
```

**Explanation:**

1. `filter` keeps the elements for which the predicate returns `true`. `Dune` (stock 0) is dropped.
2. `distinct` uses `equals()` to remove duplicates.
3. `skip(n).limit(m)` is the standard way to implement pagination.
4. `takeWhile` and `dropWhile` depend on order. `takeWhile` stops at the first `Dune`, so it never sees the
   third Tech book, `Refactoring`. `dropWhile` discards the leading Tech books and keeps everything after, including
   `Refactoring`. Use `filter` when you want every match regardless of position.

## Mapping

Mapping transforms each element into something else.

```java
BOOKS.stream().map(Book::author);

// flatMap: each book has a LIST of tags -> flatten into one stream
BOOKS.stream().flatMap(b -> b.tags().stream()).distinct();

// mapMulti (Java 16+): push zero or more results per element
BOOKS.stream().<String>mapMulti((b, out) -> {
    if (b.stock() == 0) {
        out.accept(b.title());
        out.accept("REORDER");
    }
});

BOOKS.stream().mapToInt(Book::stock).sum();
BOOKS.stream().mapToLong(Book::stock).max().getAsLong();
BOOKS.stream().mapToDouble(Book::price).sum();
Stream.of("ab", "c").flatMapToInt(String::chars).count();
```

```text
map:                   [Martin, Bloch, Herbert, Austen, Harari, Fowler]
flatMap (all tags):    [java, design, scifi, classic, bestseller]
mapMulti:              [Dune, REORDER]
mapToInt:              22
mapToLong:             8
mapToDouble:           202.0
flatMapToInt:          3
```

**Explanation:**

1. `map` is one-to-one: one book becomes one author.
2. `flatMap` is one-to-many and flattens the result. Without it you would get a `Stream<List<String>>`. With it you
   get a single `Stream<String>` of tags.
3. `mapMulti` does the same job as `flatMap` but pushes values into a consumer, which avoids creating a small
   intermediate stream per element. It suits cases where most elements produce zero or one result.
4. `mapToInt`, `mapToLong` and `mapToDouble` switch to primitive streams, which avoid boxing and provide `sum()`,
   `max()` and `average()`.

## Sorting and Peeking

```java
BOOKS.stream().map(Book::title).sorted();                                       // natural order
BOOKS.stream().sorted(Comparator.comparingDouble(Book::price));                 // by price
BOOKS.stream().sorted(Comparator.comparingDouble(Book::price).reversed());      // price, descending
BOOKS.stream().sorted(Comparator.comparing(Book::genre)
                                .thenComparingDouble(Book::price));             // genre, then price

// peek is for debugging only; do not put business logic in it
BOOKS.stream()
    .filter(b -> b.price() > 30)
    .peek(b -> System.out.println("peek: passed filter -> " + b.title()))
    .map(Book::title)
    .forEach(t -> System.out.println("forEach: " + t));
```

```text
sorted (natural):      [Clean Code, Dune, Effective Java, Emma, Refactoring, Sapiens]
by price:              [Emma, Dune, Sapiens, Clean Code, Refactoring, Effective Java]
price desc:            [Effective Java, Refactoring, Clean Code, Sapiens, Dune, Emma]
genre, then price:     [Emma, Dune, Sapiens, Clean Code, Refactoring, Effective Java]
peek: passed filter -> Clean Code
forEach: Clean Code
peek: passed filter -> Effective Java
forEach: Effective Java
peek: passed filter -> Refactoring
forEach: Refactoring
```

**Explanation:**

1. `sorted()` with no argument needs elements that implement `Comparable` (`String` does).
2. For objects, build a `Comparator` with `Comparator.comparing...`, then chain `thenComparing...` for tie-breakers and
   `reversed()` for descending order.
3. The `peek`/`forEach` output is interleaved: each element travels through the **whole** pipeline before the next one
   starts. This is a first hint of how streams execute (see [How Streams Behave](#how-streams-behave)).
4. `peek` exists for debugging. Because it may be skipped by optimizations (for example when only `count()` is
   needed), never rely on it for real work.

## Matching and Finding

These are `short-circuit` terminal operations: they stop as soon as the answer is known.

```java
BOOKS.stream().anyMatch(b -> b.stock() == 0);          // at least one?
BOOKS.stream().allMatch(b -> b.price() < 60);          // every one?
BOOKS.stream().noneMatch(b -> b.price() == 0);         // no one?

BOOKS.stream().filter(b -> b.genre().equals("Fiction"))
     .map(Book::title).findFirst().orElse("none");     // first match
BOOKS.stream().filter(b -> b.genre().equals("Tech"))
     .map(Book::title).findAny().orElse("none");       // any match (useful in parallel)

BOOKS.stream().min(Comparator.comparingDouble(Book::price)).map(Book::title).orElseThrow();
BOOKS.stream().max(Comparator.comparingDouble(Book::price)).map(Book::title).orElseThrow();
BOOKS.stream().filter(b -> b.genre().equals("Tech")).count();
```

```text
anyMatch out of stock: true
allMatch under $60:    true
noneMatch free:        true
findFirst Fiction:     Dune
findAny Tech:          Clean Code
min price:             Emma
max price:             Effective Java
count Tech:            3
```

**Explanation:**

1. `anyMatch`, `allMatch` and `noneMatch` return a `boolean`.
2. `findFirst` and `findAny` return an `Optional`, because the stream might be empty. Use `orElse`, `orElseThrow` or
   `ifPresent` to unwrap it.
3. On a sequential stream `findAny` usually returns the first element. It exists so parallel streams are free to
   return whichever match is found first.
4. `min` and `max` take a `Comparator` and also return an `Optional`.

## Reducing

`reduce` combines many values into one. It comes in three forms.

```java
// (a) no identity -> returns Optional
BOOKS.stream().map(Book::price).reduce(Double::sum).orElse(0.0);

// (b) identity + accumulator
BOOKS.stream().map(Book::stock).reduce(0, Integer::sum);

// (c) identity + accumulator + combiner (result type differs from element type)
BOOKS.stream().reduce(0.0, (total, b) -> total + b.price() * b.stock(), Double::sum);
```

```text
reduce(op):            202.0
reduce(id, op):        22
inventory value:       661.0
```

**Explanation:**

1. **Form (a)** has no starting value, so an empty stream has no result and the method returns an `Optional`.
2. **Form (b)** starts from an `identity` value (`0`), so it always returns a plain value, even for an empty stream.
3. **Form (c)** is needed when the result type (`Double`) differs from the element type (`Book`). The accumulator adds
   one book's contribution to the running total. The combiner merges partial totals when the stream runs in parallel.
4. Inventory value is `40*5 + 55*3 + 20*0 + 12*8 + 25*4 + 50*2 = 661.0`.

## Primitive Streams

`IntStream`, `LongStream` and `DoubleStream` work on primitives. They avoid boxing and add numeric helpers.

```java
DoubleSummaryStatistics stats = BOOKS.stream().mapToDouble(Book::price).summaryStatistics();
// getMin(), getMax(), getAverage(), getSum(), getCount()

BOOKS.stream().mapToDouble(Book::price).average().orElse(0);
IntStream.of(5, 3, 8).min().getAsInt();
IntStream.of(5, 3, 8).sorted().boxed().toList();                 // back to Stream<Integer>
IntStream.range(0, 2).mapToObj(i -> BOOKS.get(i).title()).toList();
IntStream.of(1, 2).asLongStream().sum();
IntStream.of(1, 2).asDoubleStream().sum();
LongStream.rangeClosed(1, 5).reduce(1, (a, b) -> a * b);         // 5! = 120
```

```text
summaryStatistics:     min=12.0 max=55.0 avg=33.666666666666664 sum=202.0 n=6
average:               33.666666666666664
min / max:             3 / 8
boxed:                 [3, 5, 8]
mapToObj:              [Clean Code, Effective Java]
asLongStream:          3
asDoubleStream:        3.0
LongStream product:    120
```

**Explanation:**

1. `summaryStatistics()` computes count, sum, min, max and average in a **single pass**.
2. `average()` returns an `OptionalDouble`, and `min()`/`max()` on an `IntStream` return an `OptionalInt`.
3. `boxed()` converts primitives to objects (`IntStream` to `Stream<Integer>`). `mapToObj` converts primitives to any
   object type.
4. `asLongStream` and `asDoubleStream` widen the primitive type.

## Collecting

`collect` is the most flexible terminal operation. It gathers the elements into a list, set, map, string or any
custom result using a `Collector`.

### Lists, Sets and Arrays

```java
BOOKS.stream().map(Book::title).limit(2).toList();                          // unmodifiable (Java 16+)
BOOKS.stream().map(Book::title).limit(2).collect(Collectors.toList());      // modifiable ArrayList
BOOKS.stream().map(Book::genre).collect(Collectors.toSet());
Stream.of("a").collect(Collectors.toUnmodifiableList());
Stream.of("a").collect(Collectors.toUnmodifiableSet());
BOOKS.stream().map(Book::genre).collect(Collectors.toCollection(TreeSet::new));
BOOKS.stream().map(Book::title).toArray(String[]::new);
```

```text
toList() unmodifiable: [Clean Code, Effective Java]
Collectors.toList:     [Clean Code, Effective Java]
toSet:                 [Tech, History, Fiction]
toUnmodifiableList:    [a]
toUnmodifiableSet:     [a]
toCollection:          [Fiction, History, Tech]
toArray:               [Clean Code, Effective Java, Dune, Emma, Sapiens, Refactoring]
```

**Explanation:**

1. `Stream.toList()` returns an **unmodifiable** list. `Collectors.toList()` returns a normal modifiable list, though the
   Java specification does not guarantee its exact type.
2. `toCollection` lets you choose the concrete type. Here a `TreeSet` sorts the genres.
3. `toSet` makes no promise about order, so the printed order of a `HashSet` may differ between Java versions.
4. `toArray(String[]::new)` creates a correctly typed array.

### Maps

```java
BOOKS.stream().collect(Collectors.toMap(Book::title, Book::price));

// duplicate keys (3 Tech books) need a merge function, else IllegalStateException
BOOKS.stream().collect(Collectors.toMap(Book::genre, Book::stock, Integer::sum));

// 4th argument picks the map type (here: keeps insertion order)
BOOKS.stream().collect(Collectors.toMap(Book::genre, Book::stock, Integer::sum, LinkedHashMap::new));

BOOKS.stream().limit(2).collect(Collectors.toUnmodifiableMap(Book::title, Book::stock));
```

```text
toMap:                 {Sapiens=25.0, Clean Code=40.0, Dune=20.0, Effective Java=55.0, Emma=12.0, Refactoring=50.0}
toMap with merge:      {Tech=10, History=4, Fiction=8}
toMap ordered:         {Tech=10, Fiction=8, History=4}
toUnmodifiableMap:     {Effective Java=3, Clean Code=5}
```

**Explanation:**

1. `toMap(keyFn, valueFn)` fails with `IllegalStateException` on a duplicate key. Titles are unique, so the first
   example works.
2. Genres repeat, so a **merge function** is required. `Integer::sum` adds the stock of books that share a genre:
   Tech is `5 + 3 + 2 = 10`.
3. The default map is a `HashMap`, so its order is unspecified. Passing `LinkedHashMap::new` keeps encounter order.

### Joining and Summarizing

```java
BOOKS.stream().map(Book::title).collect(Collectors.joining(", ", "[", "]"));  // delimiter, prefix, suffix
BOOKS.stream().collect(Collectors.counting());
BOOKS.stream().collect(Collectors.summingInt(Book::stock));
BOOKS.stream().collect(Collectors.averagingDouble(Book::price));
BOOKS.stream().collect(Collectors.summarizingInt(Book::stock)).getMax();
BOOKS.stream().collect(Collectors.minBy(Comparator.comparingDouble(Book::price)));
BOOKS.stream().collect(Collectors.maxBy(Comparator.comparingDouble(Book::price)));
BOOKS.stream().collect(Collectors.reducing(0, Book::stock, Integer::sum));
```

```text
joining:               [Clean Code, Effective Java, Dune, Emma, Sapiens, Refactoring]
counting:              6
summingInt:            22
averagingDouble:       33.666666666666664
summarizingInt:        8
minBy:                 Optional[Emma]
maxBy:                 Optional[Effective Java]
reducing:              22
```

**Explanation:** Most of these duplicate stream methods (`count()`, `mapToInt().sum()`, `min()`). They matter because
they can be used as **downstream collectors** inside `groupingBy`, as the next section shows.

## Grouping and Partitioning

`groupingBy` splits the stream into groups by a key. An optional **downstream collector** decides what to do with each
group.

```java
// titles per genre
BOOKS.stream().collect(Collectors.groupingBy(Book::genre,
    Collectors.mapping(Book::title, Collectors.toList())));

// count per genre, sorted by genre (TreeMap)
BOOKS.stream().collect(Collectors.groupingBy(Book::genre, TreeMap::new, Collectors.counting()));

// filter inside each group (keeps empty groups)
BOOKS.stream().collect(Collectors.groupingBy(Book::genre,
    Collectors.filtering(b -> b.price() > 30,
        Collectors.mapping(Book::title, Collectors.toList()))));

// flatten inside each group
BOOKS.stream().collect(Collectors.groupingBy(Book::genre,
    Collectors.flatMapping(b -> b.tags().stream(), Collectors.toSet())));

// transform each group's result
BOOKS.stream().collect(Collectors.groupingBy(Book::genre,
    Collectors.collectingAndThen(
        Collectors.maxBy(Comparator.comparingDouble(Book::price)),
        best -> best.orElseThrow().title())));

// partitioningBy: exactly two groups, true and false
BOOKS.stream().collect(Collectors.partitioningBy(
    b -> b.stock() > 0,
    Collectors.mapping(Book::title, Collectors.toList())));

// teeing (Java 12+): run two collectors at once, then merge their results
BOOKS.stream().collect(Collectors.teeing(
    Collectors.summingDouble(Book::price),
    Collectors.counting(),
    (sum, n) -> "average price = " + sum / n));
```

```text
groupingBy:            {Tech=[Clean Code, Effective Java, Refactoring], History=[Sapiens], Fiction=[Dune, Emma]}
count per genre:       {Fiction=2, History=1, Tech=3}
filtering:             {Tech=[Clean Code, Effective Java, Refactoring], History=[], Fiction=[]}
flatMapping:           {Tech=[java, design], History=[bestseller], Fiction=[classic, scifi]}
collectingAndThen:     {Tech=Effective Java, History=Sapiens, Fiction=Dune}
partitioningBy:        {false=[Dune], true=[Clean Code, Effective Java, Emma, Sapiens, Refactoring]}
teeing:                average price = 33.666666666666664
```

**Explanation:**

1. `groupingBy(classifier)` returns a `Map<Key, List<Element>>`. Adding a downstream collector changes what each group
   holds: `mapping` extracts titles, `counting` counts them.
2. The three-argument form lets you pick the map type. `TreeMap::new` sorts the keys.
3. `Collectors.filtering` filters **inside** each group, so Fiction and History still appear with empty lists. Calling
   `.filter()` on the stream before grouping would remove those keys entirely.
4. `flatMapping` is `flatMap` applied inside each group. `collectingAndThen` post-processes a collector's result, here
   unwrapping the `Optional`.
5. `partitioningBy` always produces exactly two keys, `true` and `false`, even when one side is empty.
6. `teeing` feeds every element to two collectors in a single pass and merges the two results.

## Advanced Topics

### Custom Collectors

```java
// supplier, accumulator, combiner, finisher
Collector<Book, StringJoiner, String> receipt = Collector.of(
    () -> new StringJoiner(" | "),
    (j, b) -> j.add(b.title() + " $" + b.price()),
    StringJoiner::merge,
    StringJoiner::toString);

BOOKS.stream().limit(2).collect(receipt);

// 3-argument collect: supplier, accumulator, combiner
BOOKS.stream().map(Book::title).limit(2)
     .collect(ArrayList::new, ArrayList::add, ArrayList::addAll);
```

```text
custom collector:      Clean Code $40.0 | Effective Java $55.0
collect(3 args):       [Clean Code, Effective Java]
```

**Explanation:** A collector has four parts:

| Part          | Role                                                          |
|---------------|---------------------------------------------------------------|
| `supplier`    | Creates an empty container                                    |
| `accumulator` | Adds one element to the container                             |
| `combiner`    | Merges two containers (used by parallel streams)              |
| `finisher`    | Converts the container into the final result (optional)       |

### Parallel Streams

```java
BOOKS.parallelStream().mapToDouble(Book::price).sum();
BOOKS.stream().parallel().isParallel();
BOOKS.parallelStream().sequential().isParallel();
BOOKS.parallelStream().unordered().findAny().isPresent();

BOOKS.parallelStream().forEach(b -> System.out.print(b.title() + "; "));          // any order
BOOKS.parallelStream().forEachOrdered(b -> System.out.print(b.title() + "; "));   // encounter order

BOOKS.parallelStream().collect(Collectors.toConcurrentMap(Book::title, Book::stock));
BOOKS.parallelStream().collect(Collectors.groupingByConcurrent(Book::genre, Collectors.counting()));
```

```text
parallelStream sum:    202.0
isParallel:            true
sequential:            false
unordered + findAny:   true
forEach (any order):   Emma; Effective Java; Refactoring; Dune; Sapiens; Clean Code;
forEachOrdered:        Clean Code; Effective Java; Dune; Emma; Sapiens; Refactoring;
toConcurrentMap:       {Sapiens=4, Clean Code=5, Dune=0, Effective Java=3, Emma=8, Refactoring=2}
groupingByConcurrent:  {Tech=3, History=1, Fiction=2}
```

**Explanation:**

1. `parallelStream()` or `.parallel()` splits the work across threads. `.sequential()` switches back. The last call
   in the pipeline decides the mode.
2. The `forEach (any order)` line is **different on every run**. `forEachOrdered` always follows the source order, but it
   gives up some of the parallel speed-up.
3. `unordered()` tells the stream that order does not matter, which lets `findAny` and `distinct` run faster in parallel.
4. `toConcurrentMap` and `groupingByConcurrent` accumulate into a shared concurrent map instead of merging many
   partial maps.
5. Parallel streams only pay off for large data sets or CPU-heavy work. For small lists like this one, the overhead
   makes them slower. Avoid shared mutable state inside parallel pipelines.

### Iterators, Spliterators and Closing Streams

```java
Iterator<Book> it = BOOKS.stream().iterator();
it.next().title();

Spliterator<Book> split = BOOKS.stream().spliterator();
split.estimateSize();

// onClose + try-with-resources (needed for I/O streams such as Files.lines)
try (Stream<Book> s = BOOKS.stream().onClose(() -> System.out.println("onClose: closed"))) {
    s.count();
}
```

```text
iterator:              Clean Code
spliterator size:      6
inside try:            6
onClose: closed
```

**Explanation:**

1. `iterator()` is an escape hatch to a traditional loop. `spliterator()` is the lower-level interface that streams use
   internally to split work for parallel processing.
2. Streams backed by I/O resources, such as `Files.lines(path)`, must be closed. Declare them in a
   `try-with-resources` block. `onClose` registers a handler that runs when the stream is closed.

## How Streams Behave

These are the behaviors that are most often asked about in interviews.

```java
// 1. Lazy: nothing runs without a terminal operation
Stream<Book> pending = BOOKS.stream().filter(b -> {
    System.out.println("checking " + b.title());
    return b.price() < 30;
});
System.out.println("pipeline built, nothing checked yet");

// 2. Element by element, and stops early
pending.map(Book::title).findFirst().orElse("none");

// 3. A stream can be used only once
Stream<Book> once = BOOKS.stream();
once.count();
once.count();                       // throws IllegalStateException

// 4. Streams never change the source
BOOKS.stream().sorted(Comparator.comparing(Book::title)).toList();
BOOKS.get(0).title();               // still "Clean Code"
```

```text
pipeline built, nothing checked yet
checking Clean Code
checking Effective Java
checking Dune
first cheap book:      Dune
reuse:                 IllegalStateException
source unchanged:      Clean Code
```

**Explanation:**

1. **Lazy:** building the pipeline printed nothing. Work starts only when the terminal operation (`findFirst`) is called.
2. **Element by element, with short-circuiting:** each book flows through the whole pipeline before the next one
   starts, and `findFirst` stops the moment it finds a match. Only three of the six books were checked (`Dune`, at $20,
   is the first one under $30).
3. **Single use:** after a terminal operation the stream is consumed. Calling another operation on it throws
   `IllegalStateException`. Create a new stream from the source instead.
4. **Non-destructive:** `sorted` works on a copy of the elements, and the original `BOOKS` list keeps its order.

## Quick Reference

**Intermediate operations** (lazy, return a stream)

| Purpose       | Operations                                                                  |
|---------------|-----------------------------------------------------------------------------|
| Filter/slice  | `filter`, `distinct`, `limit`, `skip`, `takeWhile`, `dropWhile`             |
| Transform     | `map`, `flatMap`, `mapMulti`, `mapToInt`, `mapToLong`, `mapToDouble`        |
| Order/debug   | `sorted`, `peek`                                                            |
| Mode          | `parallel`, `sequential`, `unordered`, `onClose`                            |

**Terminal operations** (start the work, return a result)

| Purpose       | Operations                                                                  |
|---------------|-----------------------------------------------------------------------------|
| Match/find    | `anyMatch`, `allMatch`, `noneMatch`, `findFirst`, `findAny`                 |
| Aggregate     | `count`, `min`, `max`, `reduce`, `sum`, `average`, `summaryStatistics`      |
| Collect       | `toList`, `toArray`, `collect(Collectors...)`                               |
| Consume       | `forEach`, `forEachOrdered`, `iterator`, `spliterator`                      |

**Common mistakes**

1. Forgetting a terminal operation, so nothing runs.
2. Reusing a stream after it has been consumed.
3. Using `toMap` with duplicate keys and no merge function.
4. Running an infinite stream (`iterate`, `generate`) without `limit()`.
5. Putting side effects or business logic inside `peek` or `map`.
6. Using `parallelStream()` on small data or with shared mutable state.
