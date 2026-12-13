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

# Java Generics

Generics let a class, interface, or method work with many types while the compiler still checks type safety. This
chapter covers the following concepts, all built around a single example, a **fruit shop**:

1. Type safety
2. Generic classes, static members, and nested classes
3. Generic interfaces
4. Generic methods and constructors
5. Bounded type parameters and recursive bounds
6. Comparators
7. Subtyping and variance
8. Wildcards
9. Type erasure and bridge methods
10. Reifiable types
11. Generics and arrays
12. Unchecked warnings
13. Generics and exceptions
14. Generics and reflection
15. Restrictions on generics
16. Raw types and heap pollution

The fruit hierarchy used throughout is shown below. `Fruit` objects are compared by weight and then by name, and apples
can be washed.

```text
Fruit (implements Comparable<Fruit>)
 ├── Apple (implements Washable)
 │     └── GalaApple
 └── Banana
```

## The Fruit Shop Classes

Every program in this chapter uses the classes below. Each class is in its own file, in the same package as the
programs.

```java
public interface Washable {
    String wash();
}
```

```java
import java.util.Objects;

public class Fruit implements Comparable<Fruit> {
    private final String name;
    private final int grams;

    public Fruit(String name, int grams) {
        this.name = name;
        this.grams = grams;
    }

    public String name() { return name; }

    public int grams() { return grams; }

    @Override
    public int compareTo(Fruit other) {             // by weight, then by name
        int result = Integer.compare(grams, other.grams);
        return result != 0 ? result : name.compareTo(other.name);
    }

    @Override
    public boolean equals(Object o) {               // consistent with compareTo
        return o instanceof Fruit that && grams == that.grams && name.equals(that.name);
    }

    @Override
    public int hashCode() { return Objects.hash(name, grams); }

    @Override
    public String toString() { return name + "(" + grams + "g)"; }
}
```

```java
public class Apple extends Fruit implements Washable {
    public Apple(int grams) { super("Apple", grams); }

    protected Apple(String name, int grams) { super(name, grams); }

    @Override
    public String wash() { return "Washed " + this; }
}
```

```java
public class GalaApple extends Apple {
    public GalaApple(int grams) { super("Gala", grams); }
}
```

```java
public class Banana extends Fruit {
    public Banana(int grams) { super("Banana", grams); }
}
```

The contract of `Comparable` recommends that `compareTo()` be **consistent with `equals()`**: two objects compare as
`0` exactly when they are equal.

## Type Safety

Without generics, a collection holds values of type `Object`. Any object can be added, and every value read back
must be cast. A wrong cast fails only when the program runs. Generics:

1. Detect type errors at compile time.
2. Remove the need for explicit casts.

```{note}
The compiler guarantees that the casts it inserts never fail, **provided that the code compiles without unchecked
warnings**.
```

```java
import java.util.ArrayList;
import java.util.List;

public class TypeSafety {
    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void main(String[] args) {
        List basket = new ArrayList();              // no generics
        basket.add(new Apple(180));
        basket.add(new Banana(120));                // nothing stops this

        try {
            Apple apple = (Apple) basket.get(1);    // fails at runtime
        } catch (ClassCastException e) {
            System.out.println("ClassCastException: a Banana is not an Apple");
        }

        List<Apple> apples = new ArrayList<>();     // with generics
        apples.add(new Apple(180));
        // apples.add(new Banana(120));             // compile error
        Apple apple = apples.get(0);                // no cast
        System.out.println(apple);
    }
}
```

```text
ClassCastException: a Banana is not an Apple
Apple(180g)
```

## Generic Class

A generic class declares one or more **type parameters** in angle brackets after its name. The type parameter is a
placeholder that is replaced by a **type argument** when the class is used.

```java
import java.util.ArrayList;
import java.util.List;

public class GenericClass {
    static class Box<T> {
        private final List<T> items = new ArrayList<>();

        public void add(T item) { items.add(item); }

        public T get(int index) { return items.get(index); }

        public int size() { return items.size(); }
    }

    public static void main(String[] args) {
        Box<Apple> apples = new Box<>();
        apples.add(new Apple(180));

        Box<Banana> bananas = new Box<>();
        bananas.add(new Banana(120));
        bananas.add(new Banana(130));

        System.out.println(apples.get(0) + ", count = " + apples.size());
        System.out.println(bananas.get(0) + ", count = " + bananas.size());
    }
}
```

```text
Apple(180g), count = 1
Banana(120g), count = 2
```

**Explanation:** `T` is the type parameter, while `Apple` and `Banana` are type arguments. The empty `<>`, called
the **diamond**, lets the compiler infer the type argument. One `Box` class serves both kinds of fruit.

By convention, type parameters are single capital letters:

| Letter | Usual meaning |
|--------|---------------|
| `T`    | Type          |
| `E`    | Element       |
| `K`    | Key           |
| `V`    | Value         |
| `R`    | Result        |

### Multiple Type Parameters

A generic type can declare more than one type parameter.

```java
public class MultipleTypeParameters {
    record Pair<K, V>(K key, V value) {}

    public static void main(String[] args) {
        Pair<Apple, Integer> price = new Pair<>(new Apple(180), 2);
        Pair<Banana, Boolean> stock = new Pair<>(new Banana(120), true);

        System.out.println(price);
        System.out.println(stock);
    }
}
```

```text
Pair[key=Apple(180g), value=2]
Pair[key=Banana(120g), value=true]
```

```{note}
Type arguments must be reference types. Use a wrapper class such as `Integer` instead of `int`; Java converts
between the two automatically through autoboxing.
```

### Static Members

All instantiations of a generic class share one class at runtime, so they also share its static members. A static
member cannot refer to the class's type parameter.

```java
public class StaticMembers {
    static class Crate<T extends Fruit> {
        private static int created;
        // private static T last;                   // compile error
        private final T fruit;

        Crate(T fruit) {
            this.fruit = fruit;
            created++;
        }

        static int created() { return created; }
    }

    public static void main(String[] args) {
        new Crate<Apple>(new Apple(180));
        new Crate<Banana>(new Banana(120));

        System.out.println(Crate.created());
        // System.out.println(Crate<Apple>.created());   // compile error
    }
}
```

```text
2
```

### Nested Classes

1. An **inner** (non-static) class can use the type parameters of the outer class.
2. A **static nested** class cannot, so it must declare its own.

```java
public class NestedClasses {
    static class Basket<E> {
        class Slot {                                // inner: uses the outer E
            E item;
            Slot(E item) { this.item = item; }
        }

        static class Tag<T> {                       // static nested: own parameter
            final T value;
            Tag(T value) { this.value = value; }
        }
    }

    public static void main(String[] args) {
        Basket<Apple> basket = new Basket<>();
        Basket<Apple>.Slot slot = basket.new Slot(new Apple(180));
        Basket.Tag<Banana> tag = new Basket.Tag<>(new Banana(120));

        System.out.println(slot.item + " " + tag.value);
    }
}
```

```text
Apple(180g) Banana(120g)
```

```{note}
Declaring `class Slot<E>` inside `Basket<E>` creates a **new** type variable that hides the outer `E`. Prefer static
nested classes when the nested class does not need the enclosing instance.
```

## Generic Interface

An interface can also declare type parameters. An implementing class can either:

1. Stay generic, as in `Box<T> implements Container<T>`.
2. Fix the type argument, as in `AppleCrate implements Container<Apple>`.

```java
import java.util.ArrayList;
import java.util.List;

public class GenericInterface {
    interface Container<T> {
        void add(T item);
        int size();
    }

    static class Box<T> implements Container<T> {
        private final List<T> items = new ArrayList<>();

        @Override
        public void add(T item) { items.add(item); }

        @Override
        public int size() { return items.size(); }
    }

    static class AppleCrate implements Container<Apple> {
        private int count;

        @Override
        public void add(Apple apple) { count++; }

        @Override
        public int size() { return count; }
    }

    public static void main(String[] args) {
        Container<Banana> bananas = new Box<>();
        bananas.add(new Banana(120));

        Container<Apple> crate = new AppleCrate();
        crate.add(new Apple(180));
        crate.add(new Apple(150));

        System.out.println("Bananas: " + bananas.size());
        System.out.println("Apples: " + crate.size());
    }
}
```

```text
Bananas: 1
Apples: 2
```

```{note}
A class cannot implement two instantiations of the same generic interface, such as `Comparable<Integer>` and
`Comparable<Long>`, because both erase to `Comparable`.
```

## Generic Methods and Constructors

A generic method declares its own type parameter before the return type. A constructor can do the same, even in a
class that is not generic.

```java
import java.util.List;

public class GenericMethod {
    static class Label {
        private final String text;

        <T extends Fruit & Washable> Label(T fruit) {      // generic constructor
            text = "Label: " + fruit.wash();
        }
    }

    static <T> T first(List<T> list) {                     // generic method
        return list.get(0);
    }

    public static void main(String[] args) {
        Apple apple = first(List.of(new Apple(180), new Apple(150)));
        Fruit fruit = GenericMethod.<Fruit>first(List.of(new Banana(120), apple));

        System.out.println(apple);
        System.out.println(fruit);
        System.out.println(new Label(apple).text);
    }
}
```

```text
Apple(180g)
Banana(120g)
Label: Washed Apple(180g)
```

**Explanation:** In the first call, the compiler infers that `T` is `Fruit`. In the second call, the type argument is
written explicitly with `GenericMethod.<String>first(...)`.

## Bounded Type Parameters

A bound restricts the types that can replace a type parameter. It also allows the generic code to use the members of
the bound. Java supports:

1. Upper bounds: `<T extends Fruit>`
2. Multiple bounds: `<T extends Fruit & Washable>`, with the class listed first
3. Recursive bounds: `<T extends Comparable<? super T>>`

```java
import java.util.Collection;
import java.util.List;

public class BoundedTypes {
    // Upper bound: T links both parameters to the return type
    static <T extends Fruit> T bigger(T first, T second) {
        return first.grams() >= second.grams() ? first : second;
    }

    // Multiple bounds
    static <T extends Fruit & Washable> void washAll(List<T> fruits) {
        for (T fruit : fruits) System.out.println(fruit.wash());
    }

    // Recursive bound
    static <T extends Comparable<? super T>> T largest(Collection<? extends T> items) {
        T best = null;
        for (T item : items)
            if (best == null || item.compareTo(best) > 0) best = item;
        return best;
    }

    public static void main(String[] args) {
        List<Apple> apples = List.of(new Apple(180), new Apple(150));

        Apple winner = bigger(apples.get(0), apples.get(1));   // an Apple, not just a Fruit
        System.out.println("Bigger: " + winner);
        washAll(apples);
        System.out.println("Heaviest: " + largest(apples));
    }
}
```

```text
Bigger: Apple(180g)
Washed Apple(180g)
Washed Apple(150g)
Heaviest: Apple(180g)
```

**Explanation:** `Apple` does not implement `Comparable<Apple>`; it inherits `Comparable<Fruit>` from its parent. The
`? super T` part of the recursive bound accepts this.

```{note}
A type parameter that appears only once in a method signature can usually be replaced by a wildcard. For example,
write `int totalGrams(List<? extends Fruit> fruits)` rather than `<T extends Fruit> int totalGrams(List<T> fruits)`.
`washAll()` keeps `T` because a wildcard cannot have multiple bounds.
```

### Recursive Bounds and Enums

Every enum type `E` extends `Enum<E>`, and `Enum` is declared as `Enum<E extends Enum<E>>`. The bound says that `E`
is a type that can be compared only with its own kind.

```java
public class RecursiveBound {
    enum Ripeness { GREEN, RIPE, OVERRIPE }

    static <E extends Enum<E>> E next(E value) {
        E[] all = value.getDeclaringClass().getEnumConstants();
        return all[(value.ordinal() + 1) % all.length];
    }

    public static void main(String[] args) {
        Banana banana = new Banana(120);
        System.out.println(banana + " becomes " + next(Ripeness.GREEN));
        System.out.println(Ripeness.GREEN.compareTo(Ripeness.RIPE) < 0);
    }
}
```

```text
Banana(120g) becomes RIPE
true
```

## Comparators

`Comparable` defines the **natural ordering** of a class. A `Comparator<T>` defines any other ordering, without
changing the class. Methods that accept one usually declare it as `Comparator<? super T>`, so that a comparator of
fruits can also order apples.

```java
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public class Comparators {
    public static void main(String[] args) {
        Comparator<Fruit> byWeight = Comparator.comparingInt(Fruit::grams);
        Comparator<Fruit> byName = Comparator.comparing(Fruit::name);

        List<Apple> apples = new ArrayList<>(List.of(
                new GalaApple(150), new Apple(180), new Apple(150)));

        apples.sort(byWeight.thenComparing(byName));     // Comparator<Fruit> sorts apples
        System.out.println(apples);

        apples.sort(byWeight.reversed().thenComparing(byName));
        System.out.println(apples);
    }
}
```

```text
[Apple(150g), Gala(150g), Apple(180g)]
[Apple(180g), Apple(150g), Gala(150g)]
```

## Subtyping and Variance

The **Substitution Principle** says that wherever a value of some type is expected, a value of a subtype may be
supplied. An `Apple` can be used wherever a `Fruit` is expected. For containers of those types, there are three cases:

| Variance      | Meaning, given that `Apple` is a subtype of `Fruit`           | In Java              |
|---------------|---------------------------------------------------------------|----------------------|
| Invariant     | `List<Apple>` and `List<Fruit>` are unrelated.                | Generic types        |
| Covariant     | `Apple[]` is a subtype of `Fruit[]`.                          | Arrays, `? extends`  |
| Contravariant | `List<Fruit>` is a subtype of `List<? super Apple>`.          | `? super`            |

Arrays are covariant, so a mistake with them is found only at runtime.

```java
import java.util.ArrayList;
import java.util.List;

public class Invariance {
    public static void main(String[] args) {
        List<Apple> apples = new ArrayList<>();
        // List<Fruit> fruits = apples;             // compile error

        Fruit[] array = new Apple[1];               // allowed for arrays
        try {
            array[0] = new Banana(120);
        } catch (ArrayStoreException e) {
            System.out.println("ArrayStoreException: cannot store a Banana in an Apple array");
        }
    }
}
```

```text
ArrayStoreException: cannot store a Banana in an Apple array
```

**Explanation:** If `List<Fruit> fruits = apples;` were allowed, a `Banana` could be added through `fruits` into a
list that should hold only apples.

## Wildcards

The wildcard `?` represents an unknown type. It restores flexibility that invariance removes.

| Wildcard                  | Name          | Read as       | Can add             |
|---------------------------|---------------|---------------|---------------------|
| `List<?>`                 | Unbounded     | `Object`      | Only `null`         |
| `List<? extends Fruit>`   | Upper bounded | `Fruit`       | Only `null`         |
| `List<? super GalaApple>` | Lower bounded | `Object`      | `GalaApple` objects |

Use the **PECS** rule, *Producer Extends, Consumer Super*:

1. Use `? extends T` when a parameter only **produces** values for the method to read.
2. Use `? super T` when a parameter only **consumes** values that the method writes.

```java
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Wildcards {
    static int count(List<?> list) {                              // unbounded
        return list.size();
    }

    static int totalGrams(List<? extends Fruit> source) {         // producer
        int total = 0;
        for (Fruit fruit : source) total += fruit.grams();
        return total;
    }

    static void addGala(List<? super GalaApple> target) {         // consumer
        target.add(new GalaApple(140));
    }

    static <T> void move(List<? extends T> from, List<? super T> to) {
        to.addAll(from);                                          // read from, write to
    }

    static void swapEnds(List<?> list) {                          // wildcard capture
        swapHelper(list);
    }

    private static <E> void swapHelper(List<E> list) {
        Collections.swap(list, 0, list.size() - 1);
    }

    public static void main(String[] args) {
        List<Banana> bananas = List.of(new Banana(120), new Banana(130));

        List<Fruit> shelf = new ArrayList<>();
        addGala(shelf);
        move(bananas, shelf);

        System.out.println("Count: " + count(shelf));
        System.out.println("Total: " + totalGrams(shelf));
        swapEnds(shelf);
        System.out.println(shelf);
    }
}
```

```text
Count: 3
Total: 390
[Banana(130g), Banana(120g), Gala(140g)]
```

**Explanation:** Elements cannot be written back into a `List<?>` directly. The private method `swapHelper()` gives
the unknown type a name, `E`, which makes the swap possible. This technique is called **wildcard capture**.

```{important}
Do **not** use a wildcard when a method both reads from and writes to the same structure with the same element type.
Use an exact type or a type parameter.
```

### Restrictions on Wildcards

A wildcard cannot appear at the top level in any of these places. Nested wildcards are allowed.

```java
import java.util.ArrayList;
import java.util.List;

public class WildcardRestrictions {
    static <T> List<T> emptyShelf() { return new ArrayList<>(); }

    // static class Shelf extends ArrayList<?> {}   // compile error
    static class Shelves extends ArrayList<List<?>> {
        private static final long serialVersionUID = 1L;
    }

    public static void main(String[] args) {
        // List<?> a = new ArrayList<?>();          // compile error
        // List<?> b = WildcardRestrictions.<?>emptyShelf();   // compile error

        List<List<?>> shelves = new ArrayList<>();  // nested wildcard
        shelves.add(List.of(new Apple(180)));
        shelves.add(List.of(new Banana(120)));
        System.out.println(shelves);
    }
}
```

```text
[[Apple(180g)], [Banana(120g)]]
```

## Type Erasure

The compiler checks generic types and then **erases** them. Each type parameter is replaced by its first bound, or by
`Object` if it has none, and casts are inserted where needed. This keeps generic code compatible with older Java code.

```java
import java.util.ArrayList;
import java.util.List;

public class TypeErasure {
    public static void main(String[] args) {
        List<Apple> apples = new ArrayList<>();
        List<Banana> bananas = new ArrayList<>();

        System.out.println(apples.getClass() == bananas.getClass());
        System.out.println(apples.getClass().getSimpleName());
    }
}
```

```text
true
ArrayList
```

```{note}
The compiler may also generate **bridge methods** so that method overriding keeps working after erasure. For example,
a class implementing `Comparable<Fruit>` receives a hidden `compareTo(Object)` method.
```

### Erasure Rules

| Source type                                    | Erasure                  |
|------------------------------------------------|--------------------------|
| `List<Apple>`, `List<List<Apple>>`             | `List`                   |
| `List<Apple>[]`                                | `List[]`                 |
| `T` with no bound                              | `Object`                 |
| `T extends Fruit`                              | `Fruit`                  |
| `T extends Fruit & Washable` (leftmost bound)  | `Fruit`                  |
| `int`, `Apple`                                 | Unchanged                |

The compiler effectively turns this:

```text
List<Apple> apples = new ArrayList<>();
Apple apple = apples.get(0);
```

into this:

```text
List apples = new ArrayList();
Apple apple = (Apple) apples.get(0);
```

### Bridge Methods

After erasure, `Comparable` declares `compareTo(Object)`, but `Fruit` declares `compareTo(Fruit)`. The compiler
adds a **bridge method** to connect them. Reflection shows both.

```java
import java.lang.reflect.Method;
import java.util.Arrays;
import java.util.Comparator;

public class BridgeMethods {
    public static void main(String[] args) {
        Arrays.stream(Fruit.class.getDeclaredMethods())
              .filter(m -> m.getName().equals("compareTo"))
              .sorted(Comparator.comparing(Method::isBridge))
              .forEach(m -> System.out.println(
                      m.getParameterTypes()[0].getSimpleName() + " bridge=" + m.isBridge()));
    }
}
```

```text
Fruit bridge=false
Object bridge=true
```

## Reifiable Types

A type is **reifiable** when it is completely represented at runtime, so erasure removes nothing from it.

| Reifiable                         | Not reifiable                        |
|-----------------------------------|--------------------------------------|
| Primitives, such as `int`         | Type variables, such as `T`          |
| Non-generic types, such as `Apple`| `List<Apple>`                        |
| Raw types, such as `List`         | `List<? extends Fruit>`              |
| `List<?>`, `Map<?, ?>`            | `List<? super Apple>`                |
| Arrays of reifiable types         | Arrays of non-reifiable types        |

Instance tests, array creation, and `catch` clauses need information at runtime, so they are limited by this rule.
Since Java 16, `instanceof` also accepts a parameterized type when the compiler can prove that the test is safe.

```java
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

public class ReifiableTypes {
    static int size(Object o) {
        // if (o instanceof List<Apple> list) return list.size();    // compile error
        if (o instanceof List<?> list) return list.size();           // reifiable
        return -1;
    }

    static <T> boolean isList(Collection<T> items) {
        return items instanceof List<T>;                             // provably safe
    }

    public static void main(String[] args) {
        System.out.println(size(new ArrayList<>(List.of(new Apple(180)))));
        System.out.println(isList(List.of(new Banana(120))));
    }
}
```

```text
1
true
```

## Generics and Arrays

Arrays know their element type at runtime, but generic types do not. For this reason, `new T[10]` and
`new List<String>[10]` do not compile. An array of `T` can be created in two ways:

1. Copy the type from an existing array, using `array.getClass().getComponentType()`.
2. Pass a `Class<T>` object to `Array.newInstance()`.

```java
import java.lang.reflect.Array;
import java.util.Arrays;
import java.util.List;

public class GenericArrays {
    @SuppressWarnings("unchecked")          // safe: the array is created with the element type
    static <T> T[] toArray(List<T> items, Class<T> type) {
        T[] result = (T[]) Array.newInstance(type, items.size());
        for (int i = 0; i < result.length; i++) result[i] = items.get(i);
        return result;
    }

    @SuppressWarnings("unchecked")          // unsafe: really an Object[]
    static <T> T[] wrongArray(int size) {
        return (T[]) new Object[size];
    }

    public static void main(String[] args) {
        // List<Apple>[] baskets = new List<Apple>[10];    // compile error

        Apple[] apples = toArray(List.of(new Apple(180), new Apple(150)), Apple.class);
        System.out.println(Arrays.toString(apples));

        try {
            Apple[] broken = wrongArray(2);
        } catch (ClassCastException e) {
            System.out.println("ClassCastException: Object[] is not an Apple[]");
        }
    }
}
```

```text
[Apple(180g), Apple(150g)]
ClassCastException: Object[] is not an Apple[]
```

Two principles prevent these problems:

| Principle             | Rule                                                                            |
|-----------------------|---------------------------------------------------------------------------------|
| Truth in Advertising  | An array's runtime type must be a subtype of the erasure of its declared type.  |
| Indecent Exposure     | Never publicly expose an array whose element type is not reifiable.             |

`wrongArray()` breaks the first principle. The next program shows what happens when the second one is broken: the
array accepts a list of the wrong type, and the failure appears later.

```java
import java.util.List;

public class IndecentExposure {
    @SuppressWarnings({"unchecked", "rawtypes"})
    static List<Apple>[] appleBaskets() {
        List<Apple>[] baskets = (List<Apple>[]) new List[1];
        baskets[0] = List.of(new Apple(180));
        return baskets;                                 // exposed to callers
    }

    public static void main(String[] args) {
        List<Apple>[] apples = appleBaskets();
        List<? extends Fruit>[] fruits = apples;
        fruits[0] = List.of(new Banana(120));           // no ArrayStoreException

        try {
            Apple apple = apples[0].get(0);
        } catch (ClassCastException e) {
            System.out.println("ClassCastException: a Banana is not an Apple");
        }
    }
}
```

```text
ClassCastException: a Banana is not an Apple
```

## Unchecked Warnings

An **unchecked warning** means that the compiler cannot verify type safety. Remove the cause when possible. If the
code is known to be safe:

1. Add `@SuppressWarnings("unchecked")` to the smallest possible scope, such as one local variable declaration.
2. Write a comment that explains why the code is safe.

```java
import java.util.List;

public class UncheckedWarnings {
    static List<Apple> asApples(List<Fruit> fruits) {
        for (Fruit fruit : fruits)
            if (!(fruit instanceof Apple))
                throw new IllegalArgumentException("Not an apple: " + fruit);

        @SuppressWarnings("unchecked")      // safe: every element was checked above
        List<Apple> apples = (List<Apple>) (List<?>) fruits;
        return apples;
    }

    public static void main(String[] args) {
        System.out.println(asApples(List.of(new Apple(180), new GalaApple(150))));
        try {
            asApples(List.of(new Apple(180), new Banana(120)));
        } catch (IllegalArgumentException e) {
            System.out.println(e.getMessage());
        }
    }
}
```

```text
[Apple(180g), Gala(150g)]
Not an apple: Banana(120g)
```

```{note}
The check holds only at the moment of the cast. Both variables refer to the same list, so later changes through the
original reference are not checked.
```

## Generics and Exceptions

1. A generic class cannot extend `Throwable`.
2. A `catch` clause cannot use a type variable.
3. A `throws` clause **can** use a type variable.

```java
public class GenericExceptions {
    static class SpoiledFruitException extends Exception {
        private static final long serialVersionUID = 1L;
        SpoiledFruitException(Fruit fruit) { super(fruit + " is spoiled"); }
    }

    // static class FruitException<T> extends Exception {}   // compile error

    interface Check<X extends Exception> {
        void run() throws X;
    }

    static <X extends Exception> void inspect(Check<X> check) throws X {
        check.run();
    }

    public static void main(String[] args) {
        try {
            GenericExceptions.<SpoiledFruitException>inspect(() -> {
                throw new SpoiledFruitException(new Banana(120));
            });
        } catch (SpoiledFruitException e) {
            System.out.println(e.getMessage());
        }
    }
}
```

```text
Banana(120g) is spoiled
```

## Generics and Reflection

Generics affect reflection in two ways:

1. `Class<T>` is itself generic. `Apple.class` has the type `Class<Apple>`, so `cast()` needs no explicit cast. There
   is no `List<String>.class`; only `List.class` exists.
2. Generic declarations are recorded in the class file, so reflection can read them, even though objects do not
   carry their type arguments.

```java
import java.util.ArrayList;
import java.util.List;

public class Reflection {
    static class Shelf {
        List<Apple> apples = new ArrayList<>();
    }

    public static void main(String[] args) throws NoSuchFieldException {
        Class<Apple> type = Apple.class;
        Apple apple = type.cast(new Apple(180));
        System.out.println(apple);

        var field = Shelf.class.getDeclaredField("apples");
        System.out.println(field.getType().getSimpleName());         // erased type
        System.out.println(field.getGenericType().getTypeName());    // declared type
    }
}
```

```text
Apple(180g)
List
java.util.List<Apple>
```

## Restrictions on Generics

Most restrictions result from type erasure.

| Not allowed                              | Alternative or reason                       |
|------------------------------------------|---------------------------------------------|
| `Box<int>`                               | Use `Box<Integer>`.                         |
| `new T()`                                | Pass a `Supplier<T>`.                       |
| `new T[10]`                              | Use a `List<T>`.                            |
| `obj instanceof Box<Apple>` for `Object` | Use `obj instanceof Box<?>`.                |
| `static T item;`                         | Static members are shared by all instances. |
| Generic exception class                  | A generic class cannot extend `Throwable`.  |
| Overloads differing only in `<...>`      | Both erase to the same signature.           |

When the type is needed at runtime, pass a `Class<T>` object, known as a **type token**.

```java
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

public class Restrictions {
    static <T> T create(Supplier<T> supplier) {             // instead of new T()
        return supplier.get();
    }

    static <T> List<T> onlyType(List<?> source, Class<T> type) {
        List<T> result = new ArrayList<>();
        for (Object item : source)
            if (type.isInstance(item)) result.add(type.cast(item));
        return result;
    }

    public static void main(String[] args) {
        System.out.println(create(() -> new Apple(180)));

        List<Fruit> shelf = List.of(new Apple(180), new Banana(120), new GalaApple(150));
        System.out.println(onlyType(shelf, Apple.class));
    }
}
```

```text
Apple(180g)
[Apple(180g), Gala(150g)]
```

## Raw Types and Heap Pollution

A **raw type** is a generic type used without type arguments. It exists for backward compatibility and turns off
generic type checking. **Heap pollution** occurs when a variable of a parameterized type refers to an object that
does not match that type.

```java
import java.util.ArrayList;
import java.util.List;

public class HeapPollution {
    @SafeVarargs
    static <T> List<T> basketOf(T... fruits) {
        List<T> basket = new ArrayList<>();
        for (T fruit : fruits) basket.add(fruit);   // only reads the array
        return basket;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void main(String[] args) {
        List<Apple> apples = basketOf(new Apple(180));

        List raw = apples;                  // raw type
        raw.add(new Banana(120));           // pollutes the list

        try {
            Apple apple = apples.get(1);    // fails here, far from the cause
        } catch (ClassCastException e) {
            System.out.println("ClassCastException while reading an Apple");
        }
    }
}
```

```text
ClassCastException while reading an Apple
```

Prefer `List<?>` to the raw type `List` when the element type is unknown:

| Type           | Accepts             | Can add        | Type checked |
|----------------|---------------------|----------------|--------------|
| `List`         | Any list            | Anything       | No           |
| `List<?>`      | Any list            | Only `null`    | Yes          |
| `List<Object>` | Only `List<Object>` | Any object     | Yes          |

`@SafeVarargs` is allowed only on constructors and on methods that cannot be overridden (`static`, `final`, or
`private`). It is a promise by the author; the compiler does not verify it.

```{note}
Generic varargs can also cause heap pollution. Add `@SafeVarargs` only when the method does not store anything into
the varargs array or expose it to other code.
```

## Summary

| Concept         | Key point                                        |
|-----------------|--------------------------------------------------|
| Type parameter  | A placeholder for a type, such as `T`.           |
| Bounded type    | `extends` limits the allowed type arguments.     |
| Invariance      | `List<Apple>` is not a `List<Fruit>`.            |
| Wildcards       | Producer `extends`, consumer `super`.            |
| Type erasure    | Type arguments are mostly unavailable at runtime. |
| Raw types       | Avoid them in new code.                          |
| Reifiable type  | A type fully known at runtime.                   |
| Arrays          | Avoid arrays of non-reifiable types.             |
| Unchecked cast  | Suppress narrowly, and explain why it is safe.   |
| Comparator      | Declare it as `Comparator<? super T>`.           |