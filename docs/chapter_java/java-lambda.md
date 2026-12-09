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

# Java Lambda Expressions

A `lambda expression` (Java 8+) is a short block of code that takes parameters and returns a value. It is an anonymous
function: it has no name, no return type declaration, and it can be passed around like data. A lambda provides the
implementation of the single abstract method of a `functional interface`.

Key characteristics:

1. A lambda expression is an instance of a functional interface, written without a class or a method name.
2. It lets you pass behavior (not just data) as a method argument or return it from a method.
3. It is the foundation of the Streams API, `Optional`, and the modern Collections methods.

The general syntax is:

```java
(parameters) -> expression
(parameters) -> { statements; }
```

Consider printing a message from a `Runnable`. Before Java 8 this required an anonymous inner class. A lambda does the
same job in one line.

```java
public class Main {
    public static void main(String[] args) {
        // Anonymous inner class: verbose
        Runnable before = new Runnable() {
            @Override
            public void run() {
                System.out.println("Hello from anonymous class");
            }
        };

        // Lambda expression: same behavior, one line
        Runnable after = () -> System.out.println("Hello from lambda");

        before.run();
        after.run();
    }
}
```

```text
Hello from anonymous class
Hello from lambda
```

**Explanation:**

1. `Runnable` is a functional interface: its only abstract method is `void run()`.
2. The lambda `() -> System.out.println(...)` supplies the body of `run()`. The compiler infers that it is a `Runnable`
   from the type of the variable it is assigned to.
3. Both objects behave identically. The lambda removes the boilerplate.

## Sample Data

The remaining examples reuse the `Employee` record and the `staff` list below. Where an example says
"same as in Sample Data", that code is repeated exactly as shown here.

```java
import java.util.*;

record Employee(String name, String dept, double salary, int age) {
    boolean isSenior() { return age >= 40; }
}

public class Main {
    public static void main(String[] args) {
        List<Employee> staff = List.of(
            new Employee("Alice", "IT", 90000, 45),
            new Employee("Bob", "IT", 70000, 30),
            new Employee("Carol", "HR", 60000, 50),
            new Employee("Dave", "HR", 55000, 28),
            new Employee("Eve", "Sales", 65000, 35));

        staff.forEach(e -> System.out.println(e));
    }
}
```

```text
Employee[name=Alice, dept=IT, salary=90000.0, age=45]
Employee[name=Bob, dept=IT, salary=70000.0, age=30]
Employee[name=Carol, dept=HR, salary=60000.0, age=50]
Employee[name=Dave, dept=HR, salary=55000.0, age=28]
Employee[name=Eve, dept=Sales, salary=65000.0, age=35]
```

**Explanation:** `Employee` is a `record`, so it gets a constructor, accessors such as `name()` and `salary()`,
`toString()`, `equals()` and `hashCode()` automatically. `List.of(...)` creates an immutable list.
`staff.forEach(...)` receives a lambda, which is our first use of a lambda with the Collections API.

## Syntax Variations

A lambda can be written in several forms depending on the number of parameters and the size of the body.

```java
import java.util.function.*;

record Employee(String name, String dept, double salary, int age) {}

public class Main {
    public static void main(String[] args) {
        Employee alice = new Employee("Alice", "IT", 90000, 45);

        // No parameters
        Runnable noArg = () -> System.out.println("no-arg lambda");

        // One parameter: parentheses are optional
        Function<Employee, String> oneArg = e -> e.name();

        // Two parameters: parentheses required
        BiFunction<Double, Double, Double> twoArg = (a, b) -> a + b;

        // Explicit parameter types
        BinaryOperator<Integer> typed = (Integer a, Integer b) -> a * b;

        // Block body: braces and an explicit return
        Supplier<String> block = () -> {
            String s = "block";
            return s.toUpperCase();
        };

        noArg.run();
        System.out.println(oneArg.apply(alice));
        System.out.println(twoArg.apply(1.5, 2.5));
        System.out.println(typed.apply(3, 4));
        System.out.println(block.get());
    }
}
```

```text
no-arg lambda
Alice
4.0
12
BLOCK
```

**Explanation:**

| Form                | Example                         | Notes                                                         |
|---------------------|---------------------------------|---------------------------------------------------------------|
| No parameters       | `() -> ...`                     | Empty parentheses are required.                               |
| One parameter       | `e -> ...`                      | Parentheses are optional when the type is inferred.           |
| Multiple parameters | `(a, b) -> ...`                 | Parentheses are required.                                     |
| Explicit types      | `(Integer a, Integer b) -> ...` | Either all parameters have types or none do.                  |
| Expression body     | `... -> a + b`                  | The value of the expression is returned automatically.        |
| Block body          | `... -> { ...; return x; }`     | Use braces and `return` when the body has several statements. |

Type inference means you rarely write parameter types: the compiler knows them from the target functional interface.

## Custom Functional Interfaces

You can declare your own functional interface. It must have exactly one abstract method, but it may also contain
`default` and `static` methods. The `@FunctionalInterface` annotation makes the compiler verify this rule.

```java
public class Main {
    @FunctionalInterface
    interface SalaryRule {
        double apply(double salary);

        // Default method: chains two rules into one
        default SalaryRule then(SalaryRule next) {
            return s -> next.apply(this.apply(s));
        }

        // Static method: a rule that changes nothing
        static SalaryRule none() {
            return s -> s;
        }
    }

    public static void main(String[] args) {
        SalaryRule bonus = s -> s + 5000;
        SalaryRule tax = s -> s * 0.8;

        System.out.println(bonus.apply(60000));
        System.out.println(bonus.then(tax).apply(60000));
        System.out.println(SalaryRule.none().apply(60000));
    }
}
```

```text
65000.0
52000.0
60000.0
```

**Explanation:**

1. `SalaryRule` has one abstract method, `apply(double)`, so a lambda can implement it.
2. `bonus.then(tax)` returns a new `SalaryRule` that applies `bonus` first and then `tax`: `(60000 + 5000) * 0.8 = 52000`.
3. Inside the default method, `this` refers to the `SalaryRule` on which `then` was called.
4. `SalaryRule.none()` is a static factory that returns a lambda. It is called on the interface name.

## Built-in Functional Interfaces

The `java.util.function` package provides ready-made functional interfaces, so you seldom need to write your own.

| Interface                                  | Abstract method                      | Shape            | Typical use                   |
|--------------------------------------------|--------------------------------------|------------------|-------------------------------|
| `Predicate<T>`                             | `boolean test(T t)`                  | `T -> boolean`   | Filtering, conditions         |
| `Function<T, R>`                           | `R apply(T t)`                       | `T -> R`         | Transforming, mapping         |
| `Consumer<T>`                              | `void accept(T t)`                   | `T -> void`      | Performing an action          |
| `Supplier<T>`                              | `T get()`                            | `() -> T`        | Creating or providing a value |
| `UnaryOperator<T>`                         | `T apply(T t)`                       | `T -> T`         | Same-type transformation      |
| `BinaryOperator<T>`                        | `T apply(T a, T b)`                  | `(T, T) -> T`    | Combining two values          |
| `BiFunction<T, U, R>`                      | `R apply(T t, U u)`                  | `(T, U) -> R`    | Two-input transformation      |
| `BiConsumer<T, U>`                         | `void accept(T t, U u)`              | `(T, U) -> void` | Two-input action              |
| `IntPredicate`, `ToDoubleFunction<T>`, ... | `test(int)`, `applyAsDouble(T)`, ... | primitive forms  | Avoid boxing                  |

The first four interfaces cover most situations.

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        Predicate<Employee> isIT = e -> e.dept().equals("IT");                      // T -> boolean
        Function<Employee, Double> salaryOf = e -> e.salary();                      // T -> R
        Consumer<Employee> print = e -> System.out.println("  " + e);               // T -> void
        Supplier<Employee> newHire = () -> new Employee("Zed", "IT", 50000, 22);    // () -> T

        System.out.println(isIT.test(staff.get(0)));
        System.out.println(salaryOf.apply(staff.get(1)));
        print.accept(newHire.get());
    }
}
```

```text
true
70000.0
  Employee[name=Zed, dept=IT, salary=50000.0, age=22]
```

The remaining interfaces are specializations of these.

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        UnaryOperator<String> upper = String::toUpperCase;           // T -> T
        BinaryOperator<Double> max = Math::max;                      // (T, T) -> T
        BiConsumer<String, Double> show = (n, s) -> System.out.println("  " + n + "=" + s);
        IntPredicate even = n -> n % 2 == 0;                         // primitive int, no boxing
        ToDoubleFunction<Employee> toD = Employee::salary;           // returns a primitive double

        System.out.println(upper.apply("abc"));
        System.out.println(max.apply(1.0, 2.0));
        show.accept("Alice", 90000.0);
        System.out.println(even.test(4));
        System.out.println(toD.applyAsDouble(staff.get(2)));
    }
}
```

```text
ABC
2.0
  Alice=90000.0
true
60000.0
```

**Explanation:**

1. `Predicate` answers a yes/no question about its input, `Function` converts one type to another, `Consumer` uses a value
   without returning anything, and `Supplier` produces a value from nothing.
2. `UnaryOperator<T>` is a `Function<T, T>` and `BinaryOperator<T>` is a `BiFunction<T, T, T>`.
3. Primitive specializations such as `IntPredicate` and `ToDoubleFunction` avoid the cost of boxing `int` and `double`
   into `Integer` and `Double`.
4. `String::toUpperCase` and `Math::max` are method references, covered below.

## Composing Lambdas

Many functional interfaces contain default methods that combine two functions into a new one.

```java
import java.util.*;
import java.util.function.*;

// Employee record (with isSenior): same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        Predicate<Employee> isIT = e -> e.dept().equals("IT");
        Predicate<Employee> seniorIT = isIT.and(Employee::isSenior);   // and / or / negate
        Predicate<Employee> notIT = isIT.negate();

        Function<Double, Double> plus10 = s -> s * 1.10;
        Function<Double, Double> minus1k = s -> s - 1000;

        System.out.println(seniorIT.test(staff.get(0)));                // Alice: IT and 45
        System.out.println(notIT.test(staff.get(0)));
        System.out.println(plus10.andThen(minus1k).apply(1000.0));      // plus10 first, then minus1k
        System.out.println(plus10.compose(minus1k).apply(1000.0));      // minus1k first, then plus10
    }
}
```

```text
true
false
100.0
0.0
```

**Explanation:**

1. `Predicate` provides `and`, `or` and `negate` to build complex conditions from simple ones.
2. `f.andThen(g)` means `g(f(x))`: `1000 * 1.10 = 1100`, then `1100 - 1000 = 100`.
3. `f.compose(g)` means `f(g(x))`: `1000 - 1000 = 0`, then `0 * 1.10 = 0`.
4. Composition lets you assemble small, reusable lambdas instead of writing one large one.

## Method References

When a lambda only calls an existing method, a `method reference` (`::`) is a shorter alternative. Java has four kinds.

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data, plus a static comparator method:
//     static int byAge(Employee a, Employee b) { return Integer.compare(a.age(), b.age()); }

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        Function<String, Integer> staticRef = Integer::parseInt;       // 1. static method
        Consumer<Object> boundRef = System.out::println;               // 2. bound instance method
        Function<Employee, String> unboundRef = Employee::name;        // 3. unbound instance method
        Function<String, StringBuilder> ctorRef = StringBuilder::new;  // 4. constructor
        Supplier<List<Employee>> listCtor = ArrayList::new;            // 4. constructor (no-arg)
        Comparator<Employee> byAge = Employee::byAge;                  // static, two arguments

        System.out.println(staticRef.apply("42"));
        System.out.println(unboundRef.apply(staff.get(1)));
        System.out.println(ctorRef.apply("sb"));
        System.out.println(listCtor.get().size());
        boundRef.accept("bound ref");
        System.out.println(byAge.compare(staff.get(0), staff.get(1)));
    }
}
```

```text
42
Bob
sb
0
bound ref
1
```

**Explanation:**

| Kind                    | Syntax                | Equivalent lambda            |
|-------------------------|-----------------------|------------------------------|
| Static method           | `Integer::parseInt`   | `s -> Integer.parseInt(s)`   |
| Bound instance method   | `System.out::println` | `x -> System.out.println(x)` |
| Unbound instance method | `Employee::name`      | `e -> e.name()`              |
| Constructor             | `StringBuilder::new`  | `s -> new StringBuilder(s)`  |

1. A **bound** reference names a specific object (`System.out`) before `::`.
2. An **unbound** reference names a type (`Employee`). The first lambda argument becomes the receiver of the call.
3. For a constructor reference, the compiler picks the constructor that matches the functional interface. `Function`
   selects `StringBuilder(String)`, while `Supplier` selects the no-arg constructor of `ArrayList`.
4. `Employee::byAge` fits `Comparator<Employee>` because `byAge(Employee, Employee)` returns an `int`.

## Passing and Returning Lambdas

Lambdas are values. A method can accept one as a parameter (behavior as an argument) or return one (a function factory).

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data

public class Main {
    // ACCEPTS a lambda: the caller decides what "matching" means
    static List<Employee> filter(List<Employee> list, Predicate<Employee> p) {
        List<Employee> out = new ArrayList<>();
        for (Employee e : list) {
            if (p.test(e)) out.add(e);
        }
        return out;
    }

    // RETURNS a lambda: a configurable function
    static Function<Double, Double> raiseBy(double percent) {
        return salary -> salary * (1 + percent / 100);
    }

    public static void main(String[] args) {
        // staff list: same as in Sample Data

        System.out.println(filter(staff, e -> e.salary() > 64000).size());
        System.out.println(filter(staff, e -> e.dept().equals("HR")).size());

        Function<Double, Double> tenPercent = raiseBy(10);
        System.out.println(tenPercent.apply(1000.0));
        System.out.println(raiseBy(50).apply(1000.0));
    }
}
```

```text
3
2
1100.0
1500.0
```

**Explanation:**

1. `filter` has one loop but many behaviors, because the condition is supplied by the caller as a `Predicate`.
2. `raiseBy(10)` returns a new function that remembers `percent = 10`. This is called a closure.
3. Returning a function that holds some of its arguments is a simple form of currying: `raiseBy(10)` is a ready-made
   "raise by 10%" function.

## Variable Capture

A lambda can use variables from the surrounding code, but the rules differ for local variables and fields.

1. A **local variable** captured by a lambda must be `final` or `effectively final` (never reassigned after initialization).
2. **Instance fields** and **static fields** can be read and modified freely.
3. Inside a lambda, `this` refers to the enclosing object, not to the lambda itself.

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data

public class Main {
    private String company = "Acme";   // instance fields: lambdas can read AND modify
    private int counter = 0;

    void instanceScopeDemo() {
        Runnable r = () -> {
            counter++;
            System.out.println(company + " counter=" + counter);
        };
        r.run();
        r.run();
    }

    public static void main(String[] args) {
        // staff list: same as in Sample Data

        double threshold = 60000;      // never reassigned, so effectively final
        Predicate<Employee> rich = e -> e.salary() > threshold;
        // threshold = 1;              // compile error: variable used in a lambda must be final or effectively final

        int[] holder = {0};            // workaround: a mutable container
        staff.forEach(e -> holder[0]++);

        long richCount = staff.stream().filter(rich).count();
        System.out.println("rich=" + richCount + " counted=" + holder[0]);

        new Main().instanceScopeDemo();
    }
}
```

```text
rich=3 counted=5
Acme counter=1
Acme counter=2
```

**Explanation:**

1. `threshold` is assigned once, so the lambda may capture it. Uncommenting `threshold = 1;` breaks compilation, because
   the lambda holds a copy of the value and a changing variable would make the copy inconsistent.
2. The array `holder` is itself effectively final. Only its contents change, which is allowed. This works, but in
   real code a stream operation such as `count()` is usually a cleaner alternative.
3. `counter` and `company` are fields of the object, so the lambda reaches them through `this` and can modify them.
4. Mutating captured state from a lambda is fine in simple code, but avoid it inside parallel streams, where it is not
   thread-safe.

## Comparator Lambdas

`Comparator` is a functional interface (its abstract method is `compare`), so lambdas are a natural fit for sorting.

```java
import java.util.*;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        // Lambda comparator: highest salary first
        List<Employee> bySalary = new ArrayList<>(staff);
        bySalary.sort((a, b) -> Double.compare(b.salary(), a.salary()));
        System.out.println(bySalary.stream().map(e -> e.name()).toList());

        // Comparator factory methods: department, then salary descending
        List<Employee> byDept = new ArrayList<>(staff);
        byDept.sort(Comparator.comparing(Employee::dept)
                .thenComparing(Employee::salary, Comparator.reverseOrder()));
        System.out.println(byDept.stream().map(e -> e.name()).toList());
    }
}
```

```text
[Alice, Bob, Eve, Carol, Dave]
[Carol, Dave, Alice, Bob, Eve]
```

**Explanation:**

1. `(a, b) -> Double.compare(b.salary(), a.salary())` swaps the arguments to get a descending order.
2. `Comparator.comparing(keyExtractor)` builds a comparator from a function, and `thenComparing` adds a tie-breaker.
3. `Comparator.reverseOrder()` reverses the natural order of the secondary key.
4. `List.of(...)` is immutable, so the examples copy `staff` into a new `ArrayList` before sorting.

## Lambdas in the Collections API

Since Java 8, collections have methods that accept lambdas directly.

```java
import java.util.*;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        // removeIf: remove every element that matches
        List<Employee> mutable = new ArrayList<>(staff);
        mutable.removeIf(e -> e.age() < 30);
        System.out.println(mutable.size());

        // merge: add salaries per department
        Map<String, Double> pay = new HashMap<>();
        staff.forEach(e -> pay.merge(e.dept(), e.salary(), Double::sum));
        System.out.println(new TreeMap<>(pay));

        // computeIfPresent: update only if the key exists
        pay.computeIfPresent("IT", (k, v) -> v + 1000);

        // replaceAll: transform every value
        pay.replaceAll((k, v) -> v / 1000);
        System.out.println(new TreeMap<>(pay));
    }
}
```

```text
4
{HR=115000.0, IT=160000.0, Sales=65000.0}
{HR=115.0, IT=161.0, Sales=65.0}
```

**Explanation:**

| Method                 | Lambda type  | What it does                                           |
|------------------------|--------------|--------------------------------------------------------|
| `Collection.removeIf`  | `Predicate`  | Removes all matching elements.                         |
| `Iterable.forEach`     | `Consumer`   | Runs an action for each element.                       |
| `Map.merge`            | `BiFunction` | Inserts a value, or combines it with the existing one. |
| `Map.computeIfPresent` | `BiFunction` | Recomputes a value only when the key exists.           |
| `Map.replaceAll`       | `BiFunction` | Replaces every value with the result.                  |

1. `removeIf` removed Dave (age 28), leaving four employees.
2. `merge(dept, salary, Double::sum)` starts a new entry the first time a department appears and adds to it afterwards.
3. `new TreeMap<>(pay)` is used only to print the keys in sorted order, because `HashMap` order is not guaranteed.

## Streams

The Streams API is where lambdas are used most. A stream pipeline describes *what* to compute, with each step taking a
lambda.

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

// Employee record (with isSenior): same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        // filter + map + collect
        String seniors = staff.stream()
                .filter(Employee::isSenior)
                .map(Employee::name)
                .collect(Collectors.joining(","));
        System.out.println("seniors=" + seniors);

        // primitive stream: sum without boxing
        System.out.println("total=" + staff.stream().mapToDouble(Employee::salary).sum());

        // reduce: combine all elements into one
        System.out.println("reduce=" + staff.stream().map(Employee::salary).reduce(0.0, Double::sum));

        // groupingBy: average salary per department
        Map<String, Double> byDept = staff.stream()
                .collect(Collectors.groupingBy(Employee::dept, Collectors.averagingDouble(Employee::salary)));
        System.out.println("byDept=" + new TreeMap<>(byDept));

        // partitioningBy: split into true / false groups
        System.out.println("partition=" + staff.stream()
                .collect(Collectors.partitioningBy(Employee::isSenior, Collectors.counting())));

        // anyMatch and max
        Predicate<Employee> isIT = e -> e.dept().equals("IT");
        System.out.println("anyMatch=" + staff.stream().anyMatch(isIT));
        System.out.println("max=" + staff.stream().max(Comparator.comparingDouble(Employee::salary)).get().name());
    }
}
```

```text
seniors=Alice,Carol
total=340000.0
reduce=340000.0
byDept={HR=57500.0, IT=80000.0, Sales=65000.0}
partition={false=3, true=2}
anyMatch=true
max=Alice
```

**Explanation:**

| Operation     | Kind         | Lambda type        | Purpose                                            |
|---------------|--------------|--------------------|----------------------------------------------------|
| `filter`      | intermediate | `Predicate`        | Keep matching elements.                            |
| `map`         | intermediate | `Function`         | Transform each element.                            |
| `mapToDouble` | intermediate | `ToDoubleFunction` | Produce a primitive `DoubleStream`.                |
| `collect`     | terminal     | `Collector`        | Gather results into a list, string, map and so on. |
| `reduce`      | terminal     | `BinaryOperator`   | Fold all elements into a single value.             |
| `anyMatch`    | terminal     | `Predicate`        | Check whether any element matches.                 |
| `max`         | terminal     | `Comparator`       | Find the largest element.                          |

1. Intermediate operations are lazy. Nothing runs until a terminal operation such as `collect` or `sum` is called.
2. `groupingBy` builds a `Map` keyed by department, and `partitioningBy` always produces exactly two groups: `false`
   and `true`.
3. `max` returns an `Optional`, because a stream might be empty. Calling `get()` is safe here only because we know the
   list has elements. The next section shows safer alternatives.

## Optional with Lambdas

`Optional<T>` represents a value that may be absent. Its methods take lambdas, which removes many `null` checks.

```java
import java.util.*;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        Optional<Employee> legal = staff.stream()
                .filter(e -> e.dept().equals("Legal"))
                .findFirst();

        // map + orElseGet: transform if present, otherwise compute a default
        System.out.println(legal.map(Employee::name).orElseGet(() -> "nobody"));

        // ifPresentOrElse: one lambda for each case
        legal.ifPresentOrElse(
                e -> System.out.println("found " + e.name()),
                () -> System.out.println("not found"));

        Optional<Employee> it = staff.stream()
                .filter(e -> e.dept().equals("IT"))
                .findFirst();
        System.out.println(it.map(Employee::name).orElseGet(() -> "nobody"));
    }
}
```

```text
nobody
not found
Alice
```

**Explanation:**

1. No employee works in Legal, so `findFirst()` returns an empty `Optional`.
2. `orElseGet(Supplier)` runs its lambda only when the value is absent. This differs from `orElse(value)`, which always
   evaluates its argument.
3. `ifPresentOrElse(Consumer, Runnable)` handles both outcomes without an `if` statement.

## Runnable, Callable and Threads

`Runnable` and `Callable` are both functional interfaces, so lambdas make concurrent code compact.

```java
import java.util.*;
import java.util.concurrent.Callable;

// Employee record: same as in Sample Data

public class Main {
    public static void main(String[] args) throws Exception {
        // staff list: same as in Sample Data

        // Callable: returns a value and may throw a checked exception
        Callable<Integer> task = () -> staff.size();

        // Runnable: no return value
        Thread t = new Thread(() -> System.out.println("in thread, size=" + staff.size()));
        t.start();
        t.join();

        System.out.println("callable=" + task.call());
    }
}
```

```text
in thread, size=5
callable=5
```

**Explanation:**

1. `Runnable.run()` returns nothing and cannot throw checked exceptions. `Callable.call()` returns a value and is
   declared to throw `Exception`, which is why `main` declares `throws Exception`.
2. The lambda passed to `Thread` is a `Runnable`. It captures `staff`, which is effectively final.
3. `t.join()` waits for the thread to finish, so its output appears before the `callable` line.

## Recursion and Lazy Evaluation

A lambda cannot refer to itself by name through a local variable, because the variable would not yet be initialized.
A common workaround is to store the function in an array (or a field) first. A lambda also delays its work until it is
called, which gives lazy evaluation.

```java
import java.util.*;
import java.util.function.*;

// Employee record: same as in Sample Data

public class Main {
    @SuppressWarnings("unchecked")
    public static void main(String[] args) {
        // staff list: same as in Sample Data

        // Recursive lambda: the array lets the lambda refer to itself
        Function<Integer, Integer>[] fact = new Function[1];
        fact[0] = n -> n <= 1 ? 1 : n * fact[0].apply(n - 1);
        System.out.println("5! = " + fact[0].apply(5));

        // Lazy evaluation: the average is computed only when get() is called
        Supplier<Double> lazy = () -> {
            System.out.println("computing...");
            return staff.stream().mapToDouble(Employee::salary).average().orElse(0);
        };
        System.out.println("supplier created");
        System.out.println("lazyAvg=" + lazy.get());
    }
}
```

```text
5! = 120
supplier created
computing...
lazyAvg=68000.0
```

**Explanation:**

1. `fact[0]` is assigned after the lambda is created, so the lambda can call `fact[0].apply(...)` at run time. The
   `@SuppressWarnings("unchecked")` hides the warning for creating a generic array.
2. Creating a `Supplier` does no work. The body runs on each call to `get()`, so expensive computations can be deferred
   or skipped entirely.
3. `orElse(0)` handles the empty case, because `average()` returns an `OptionalDouble`.

## Lambdas vs. Anonymous Inner Classes

A lambda can replace an anonymous class only when the target type is a functional interface. The two are not identical.

| Aspect               | Lambda                                       | Anonymous inner class       |
|----------------------|----------------------------------------------|-----------------------------|
| Target type          | Functional interface only                    | Any interface or class      |
| `this`               | The enclosing object                         | The anonymous object itself |
| Own fields and state | No                                           | Yes                         |
| Compiled form        | `invokedynamic` call, no extra `.class` file | A separate `.class` file    |
| Syntax               | Short                                        | Verbose                     |

## Summary

1. A lambda is a compact implementation of a functional interface: `(parameters) -> body`.
2. Prefer the built-in interfaces (`Predicate`, `Function`, `Consumer`, `Supplier`, and their variants) over writing
   your own.
3. Use method references when a lambda only forwards to an existing method.
4. Captured local variables must be effectively final. Fields can be modified.
5. Lambdas let you pass behavior into methods, and they power streams, `Optional` and the collection methods
   `forEach`, `removeIf`, `merge` and `replaceAll`.
6. Keep lambdas short. If the body grows beyond a few lines, move it into a named method and use a method reference.
