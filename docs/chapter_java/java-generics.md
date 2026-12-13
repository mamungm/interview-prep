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
2. Generic classes
3. Generic interfaces
4. Generic methods and constructors
5. Bounded type parameters
6. Invariance
7. Wildcards
8. Type erasure
9. Restrictions on generics
10. Raw types and heap pollution

The fruit hierarchy used throughout is shown below. `Fruit` objects are compared by weight, and apples can be washed.

```text
Fruit (implements Comparable<Fruit>)
 ├── Apple (implements Washable)
 │     └── GalaApple
 └── Banana
```

## Type Safety

Without generics, a collection holds values of type `Object`. Any object can be added, and every value read back
must be cast. A wrong cast fails only when the program runs. Generics:

1. Detect type errors at compile time.
2. Remove the need for explicit casts.

```java
import java.util.ArrayList;
import java.util.List;

public class TypeSafety {
    record Apple(int grams) {}
    record Banana(int grams) {}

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
Apple[grams=180]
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

    record Apple(int grams) {}
    record Banana(int grams) {}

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
Apple[grams=180], count = 1
Banana[grams=120], count = 2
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
        Pair<String, Integer> price = new Pair<>("Apple", 2);
        Pair<String, Boolean> stock = new Pair<>("Banana", true);

        System.out.println(price);
        System.out.println(stock);
    }
}
```

```text
Pair[key=Apple, value=2]
Pair[key=Banana, value=true]
```

```{note}
Type arguments must be reference types. Use a wrapper class such as `Integer` instead of `int`; Java converts
between the two automatically through autoboxing.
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

    record Apple(int grams) {}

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
        Container<String> labels = new Box<>();
        labels.add("Fresh");

        Container<Apple> crate = new AppleCrate();
        crate.add(new Apple(180));
        crate.add(new Apple(150));

        System.out.println("Labels: " + labels.size());
        System.out.println("Apples: " + crate.size());
    }
}
```

```text
Labels: 1
Apples: 2
```

## Generic Methods and Constructors

A generic method declares its own type parameter before the return type. A constructor can do the same, even in a
class that is not generic.

```java
import java.util.List;

public class GenericMethod {
    record Fruit(String name) {}

    static class Label {
        private final String text;

        <T> Label(T value) {                        // generic constructor
            text = "Label: " + value;
        }
    }

    static <T> T first(List<T> list) {              // generic method
        return list.get(0);
    }

    public static void main(String[] args) {
        Fruit fruit = first(List.of(new Fruit("Apple"), new Fruit("Banana")));
        String word = GenericMethod.<String>first(List.of("ripe", "raw"));

        System.out.println(fruit);
        System.out.println(word);
        System.out.println(new Label(42).text);
    }
}
```

```text
Fruit[name=Apple]
ripe
Label: 42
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
import java.util.List;

public class BoundedTypes {
    static class Fruit implements Comparable<Fruit> {
        final String name;
        final int grams;

        Fruit(String name, int grams) {
            this.name = name;
            this.grams = grams;
        }

        @Override
        public int compareTo(Fruit other) { return Integer.compare(grams, other.grams); }

        @Override
        public String toString() { return name + "(" + grams + "g)"; }
    }

    interface Washable { String wash(); }

    static class Apple extends Fruit implements Washable {
        Apple(int grams) { super("Apple", grams); }

        @Override
        public String wash() { return "Washed " + this; }
    }

    // Upper bound
    static <T extends Fruit> int totalGrams(List<T> fruits) {
        int total = 0;
        for (T fruit : fruits) total += fruit.grams;
        return total;
    }

    // Multiple bounds
    static <T extends Fruit & Washable> void washAll(List<T> fruits) {
        for (T fruit : fruits) System.out.println(fruit.wash());
    }

    // Recursive bound
    static <T extends Comparable<? super T>> T largest(List<T> items) {
        T best = items.get(0);
        for (T item : items)
            if (item.compareTo(best) > 0) best = item;
        return best;
    }

    public static void main(String[] args) {
        List<Apple> apples = List.of(new Apple(180), new Apple(150));

        System.out.println("Total: " + totalGrams(apples));
        washAll(apples);
        System.out.println("Heaviest: " + largest(apples));
    }
}
```

```text
Total: 330
Washed Apple(180g)
Washed Apple(150g)
Heaviest: Apple(180g)
```

**Explanation:** `Apple` does not implement `Comparable<Apple>`; it inherits `Comparable<Fruit>` from its parent. The
`? super T` part of the recursive bound accepts this.

## Invariance

Generic types are **invariant**. An `Apple` is a `Fruit`, but a `List<Apple>` is not a `List<Fruit>`. Arrays, in
contrast, are **covariant**, so the same mistake is found only at runtime.

```java
import java.util.ArrayList;
import java.util.List;

public class Invariance {
    static class Fruit {}
    static class Apple extends Fruit {}
    static class Banana extends Fruit {}

    public static void main(String[] args) {
        List<Apple> apples = new ArrayList<>();
        // List<Fruit> fruits = apples;             // compile error

        Fruit[] array = new Apple[1];               // allowed for arrays
        try {
            array[0] = new Banana();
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
    static class Fruit {
        final int grams;
        Fruit(int grams) { this.grams = grams; }

        @Override
        public String toString() { return getClass().getSimpleName() + "(" + grams + "g)"; }
    }
    static class Apple extends Fruit { Apple(int grams) { super(grams); } }
    static class GalaApple extends Apple { GalaApple(int grams) { super(grams); } }
    static class Banana extends Fruit { Banana(int grams) { super(grams); } }

    static int count(List<?> list) {                              // unbounded
        return list.size();
    }

    static int totalGrams(List<? extends Fruit> source) {         // producer
        int total = 0;
        for (Fruit fruit : source) total += fruit.grams;
        return total;
    }

    static void addGala(List<? super GalaApple> target) {         // consumer
        target.add(new GalaApple(140));
    }

    static <T> void move(List<? extends T> from, List<? super T> to) {
        to.addAll(from);
        // from is only read, to is only written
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
[Banana(130g), Banana(120g), GalaApple(140g)]
```

**Explanation:** Elements cannot be written back into a `List<?>` directly. The private method `swapHelper()` gives
the unknown type a name, `E`, which makes the swap possible. This technique is called **wildcard capture**.

## Type Erasure

The compiler checks generic types and then **erases** them. Each type parameter is replaced by its first bound, or by
`Object` if it has none, and casts are inserted where needed. This keeps generic code compatible with older Java code.

```java
import java.util.ArrayList;
import java.util.List;

public class TypeErasure {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>();
        List<Integer> prices = new ArrayList<>();

        System.out.println(names.getClass() == prices.getClass());
        System.out.println(names.getClass().getSimpleName());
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
    record Apple() {}
    record Banana() {}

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
        System.out.println(create(Apple::new));

        List<Object> shelf = List.of(new Apple(), new Banana(), new Apple());
        System.out.println(onlyType(shelf, Apple.class));
    }
}
```

```text
Apple[]
[Apple[], Apple[]]
```

## Raw Types and Heap Pollution

A **raw type** is a generic type used without type arguments. It exists for backward compatibility and turns off
generic type checking. **Heap pollution** occurs when a variable of a parameterized type refers to an object that
does not match that type.

```java
import java.util.ArrayList;
import java.util.List;

public class HeapPollution {
    record Apple() {}
    record Banana() {}

    @SafeVarargs
    static <T> List<T> basketOf(T... fruits) {
        List<T> basket = new ArrayList<>();
        for (T fruit : fruits) basket.add(fruit);   // only reads the array
        return basket;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static void main(String[] args) {
        List<Apple> apples = basketOf(new Apple());

        List raw = apples;                  // raw type
        raw.add(new Banana());              // pollutes the list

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

```{note}
Generic varargs can also cause heap pollution. Add `@SafeVarargs` only when the method does not store anything into
the varargs array or expose it to other code.
```

## Summary

| Concept        | Key point                                         |
|----------------|---------------------------------------------------|
| Type parameter | A placeholder for a type, such as `T`.            |
| Bounded type   | `extends` limits the allowed type arguments.      |
| Invariance     | `List<Apple>` is not a `List<Fruit>`.             |
| Wildcards      | Producer `extends`, consumer `super`.             |
| Type erasure   | Type arguments are mostly unavailable at runtime. |
| Raw types      | Avoid them in new code.                           |