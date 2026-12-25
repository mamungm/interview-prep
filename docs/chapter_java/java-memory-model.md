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

# Java Memory Model

## The Different Parts of Java Memory

### Why it matters

Every program needs memory for its data. Use it badly and the application slows down or crashes. You influence this in two ways: by writing memory-aware code and by configuring the JVM.

### Computer memory vs. storage

Think of **storage** as a bookshelf and **main memory** as your desk. Programs are kept on the shelf, but must be on the desk to run.

| | Main memory | Storage (HDD/SSD) |
|---|---|---|
| Speed | Fast | Slower |
| Keeps data without power | RAM: no, ROM: yes | Yes |
| Holds | Running programs and their data | Files kept long term |

### How Java runs

```mermaid
flowchart LR
    A[".java source"] -->|javac| B[".class bytecode"]
    B --> C["JVM for your OS"]
    C --> D["Windows / macOS / Linux"]
```

1. `javac` compiles your source code into **bytecode**.
2. The **JVM** built for your operating system runs that bytecode.

So one `.class` file works on any platform with a suitable JVM. Kotlin and Scala can also compile to bytecode.

In C and C++ you free memory yourself (`malloc` and `free`), which risks dangling pointers and leaks. Java's **garbage collector** frees objects that are no longer reachable. Leaks are still possible if you keep references you no longer need.

### Inside the JVM

```mermaid
flowchart TB
    CL["Class Loader<br/>loads and verifies classes"] --> RDA
    subgraph RDA["Runtime Data Areas"]
        direction LR
        subgraph S["Shared by all threads"]
            H["Heap"]
            M["Method Area / Metaspace"]
        end
        subgraph T["One per thread"]
            ST["JVM Stack"]
            PC["PC Register"]
            N["Native Method Stack"]
        end
    end
    RDA <--> EE["Execution Engine<br/>runs bytecode"]
    EE <--> JNI["JNI and native libraries"]
```

| Part | Job |
|---|---|
| **Class loader** | Finds, verifies and initializes classes |
| **Runtime data areas** | The memory the JVM uses while running |
| **Execution engine** | Interprets bytecode, compiles hot code (JIT) and runs garbage collection |
| **JNI** | Connects Java with native code |

| Area | Holds | Shared? |
|---|---|---|
| **Heap** | Objects | All threads |
| **Method area (Metaspace)** | Class information | All threads |
| **JVM stack** | Method frames | One per thread |
| **PC register** | Current instruction address | One per thread |
| **Native method stack** | Data for native code | One per thread |

### The stack

The stack works like a pile of plates: you add and remove only at the top. This is **LIFO** (last in, first out).

- Calling a method **pushes** a new frame.
- Returning **pops** that frame, and its local variables disappear.
- The top frame is the **current frame**, for the **current method**.

```mermaid
flowchart TB
    C["calculate() : current frame (top)"] --> B["process()"] --> A["main() (bottom)"]
```

Here `main()` called `process()`, which called `calculate()`.

#### One stack per thread

```mermaid
flowchart LR
    subgraph Metaspace
        C["Class: Person"]
        F["Fields: name, hobby"]
        M["Methods: setName(), setHobby()"]
    end
```

The current methods are `y`, `c` and `k`. Threads cannot see each other's local variables:

```java
public class Threads {
    static void count(String name) {
        int total = 0;                  // each thread has its own copy
        for (int i = 0; i < 1_000; i++) {
            total++;
        }
        System.out.println(name + ": " + total);
    }

    public static void main(String[] args) throws InterruptedException {
        Thread one = new Thread(() -> count("one"));
        Thread two = new Thread(() -> count("two"));
        one.start();
        one.join();
        two.start();
        two.join();
    }
}
```

```text
one: 1000
two: 1000
```

#### When the stack runs out

```java
public class Recursion {
    static int depth = 0;

    static void dive() {
        depth++;
        dive();          // no stopping condition
    }

    public static void main(String[] args) {
        try {
            dive();
        } catch (StackOverflowError e) {
            System.out.println("Stack overflow after many calls: " + (depth > 1000));
        }
    }
}
```

```text
Stack overflow after many calls: true
```

- `StackOverflowError`: a thread's stack has no room for another frame.
- `OutOfMemoryError`: there is not enough memory to create a stack for a new thread.

### Elements of a frame

```mermaid
flowchart LR
    F["Stack frame"] --> L["Local variable array<br/>this, parameters, locals"]
    F --> O["Operand stack<br/>workspace for calculations"]
    F --> D["Frame data<br/>constant pool link, return, exceptions"]
```

```mermaid
block-beta
    columns 3

    block:T1
        columns 1
        h1["Stack area for thread 1"]
        space
        y["Frame for method y"]
        x["Frame for method x"]
    end

    block:T2
        columns 1
        h2["Stack area for thread 2"]
        c["Frame for method c"]
        b["Frame for method b"]
        a["Frame for method a"]
    end

    block:T3
        columns 1
        h3["Stack area for thread 3"]
        space
        space
        k["Frame for method k"]
    end

    classDef title fill:none,stroke:none,font-weight:bold
    class h1,h2,h3 title
```

#### Local variable array

- Holds the method's **parameters and local variables**, accessed by index.
- Its size is fixed at compile time.
- `long` and `double` take **two slots**; other types and references take one.
- In an instance method, index 0 is `this`. A static method has no `this`, so parameters start at 0.

#### Operand stack

A scratch pad for calculations, empty when the frame is created. The JVM also uses it to pass arguments and receive return values.

```java
public class Add {
    static int add(int x, int y) {
        return x + y;
    }
}
```

Run `javap -c Add` to see the bytecode:

```text
0: iload_0      // push x
1: iload_1      // push y
2: iadd         // pop both, add, push result
3: ireturn      // return the top value
```

#### Frame data

- A reference to the class's **runtime constant pool**.
- Support for **returning** to the caller and **handling exceptions**.
- **Dynamic linking:** symbolic names are resolved to real classes, methods and fields.

### The heap

All threads share the heap. Objects are created there with `new`, and you reach them only through references.

```java
public class HeapDemo {
    static class Person {
        private String name;
        private String hobby;

        void setName(String name)   { this.name = name; }
        void setHobby(String hobby) { this.hobby = hobby; }
        public String toString()    { return name + " likes " + hobby; }
    }

    public static void main(String[] args) {
        int x = 5;
        Person p = new Person();
        p.setName("maaike");
        p.setHobby("coding");

        Person same = p;          // copies the reference, not the object
        same.setHobby("reading");

        System.out.println(x);
        System.out.println(p);
    }
}
```

```text
5
maaike likes reading
```

`p` and `same` point to **one object**, so a change through `same` is visible through `p`.

```mermaid
flowchart LR
    subgraph S["Stack area for thread 1"]
        subgraph F["Frame for method main"]
            x["int x = 5"]
            p["Person p = reference"]
        end
    end
    subgraph H["Heap area"]
        o["Person object<br/>String name = #quot;maaike#quot;<br/>String hobby = #quot;coding#quot;"]
    end
    p --> o
```

*Stack and heap after `setHobby("coding")`, before `same` is created*

`name` and `hobby` are references too. Each points to a separate `String` object:

```mermaid
flowchart LR
    subgraph Stack["Stack: main() frame"]
        X["x = 5"]
        P["p (reference)"]
    end
    subgraph Heap
        OBJ["Person object<br/>name, hobby"]
        N["String: maaike"]
        H["String: coding"]
    end
    P --> OBJ
    OBJ -->|name| N
    OBJ -->|hobby| H
```

If the heap has no room for a new object, even after garbage collection, you get `OutOfMemoryError`.

### Method area and Metaspace

The **method area** is the specification's name. **Metaspace** is HotSpot's implementation since Java 8, replacing **PermGen**.

```mermaid
flowchart LR
    subgraph F["Stack frame"]
        direction LR
        subgraph LEFT[" "]
            direction TB
            subgraph L["Local variable array"]
                direction LR
                v0["value"] ~~~ v1["value"] ~~~ v2["value"] ~~~ v3["value"] ~~~ v4["value"]
            end
            L ~~~ D["Frame data"]
        end
        subgraph O["Operand stack"]
            direction TB
            o1["value"] ~~~ o2["value"] ~~~ o3["value"]
        end
        LEFT ~~~ O
    end
    style LEFT fill:none,stroke:none
```

- Stores class metadata: structure, method bytecode, constant pool and annotations.
- Uses **native memory** and grows as needed, up to `-XX:MaxMetaspaceSize` if set.
- **Static variables:** their values are stored on the heap in HotSpot, although many descriptions list them here.

### PC register

- Holds the address of the JVM instruction its thread is executing.
- Lets a thread resume in the right place after being paused.
- Is undefined while the thread runs a native method.
- Is **not** the call stack.

### Native method stack

- Also called the **C stack**.
- Supports methods written in languages such as C.
- Each thread has its own; how it works depends on the JVM.

### Variables: primitives and references

| Kind | Holds | Examples |
|---|---|---|
| Primitive | The value itself | `int x = 5;` |
| Reference | The way to reach an object, or `null` | `Person p = new Person();` |

Local variables are in the stack frame. Fields are on the heap, inside their object.

#### Primitives and wrappers

| Primitive | Wrapper |
|---|---|
| `byte` | `Byte` |
| `short` | `Short` |
| `int` | `Integer` |
| `long` | `Long` |
| `float` | `Float` |
| `double` | `Double` |
| `char` | `Character` |
| `boolean` | `Boolean` |

Wrappers are objects. Compare them with `equals()`, not `==`:

```java
public class Wrappers {
    public static void main(String[] args) {
        Integer a = 127, b = 127;
        Integer c = 128, d = 128;

        System.out.println(a == b);
        System.out.println(c == d);
        System.out.println(c.equals(d));
    }
}
```

```text
true
false
true
```

`==` compares references. Java caches `Integer` values from -128 to 127, so `a` and `b` are the same object. With default settings, `c` and `d` are not.

### Summary

- **Stack:** method frames, private to each thread.
- **Heap:** objects, shared by all threads.
- **Metaspace:** class metadata.
- **PC register:** the current instruction.
- **Native method stack:** native code.
- **Primitives** hold values; **references** point to objects.

## Primitives and Objects in Java Memory

### The one idea to remember

A method's local variables live in its **stack frame**. Objects live on the **heap**. A variable never holds an object itself, only a **reference** to it, which you can think of as the object's address.

| What | Where it lives | Holds |
|---|---|---|
| Local primitive or parameter | Stack | The value |
| Local reference or parameter | Stack | A reference to an object |
| Primitive field | Heap, inside its object | The value |
| Reference field | Heap, inside its object | A reference to another object |

The eight primitives are `byte`, `short`, `int`, `long`, `float`, `double`, `char` and `boolean`.

### What you cannot instantiate

`new` builds an object from a **concrete** class. An interface only lists what a type can do, and an abstract class is deliberately incomplete, so neither can be built.

```java
interface Walkable {}
abstract class Human {}
class Person extends Human implements Walkable {}

Human h = new Human();       // compile error: Human is abstract
Walkable w = new Walkable(); // compile error: Walkable is an interface
```

### The fix

Keep the general type on the left and create a concrete class on the right.

```java
Human h = new Person();
Walkable w = new Person();
```

- The **left side** is the reference type. It decides which methods you may call.
- The **right side** is the object type. It decides which version of a method runs.

### Code to trace

```java
class Person {
    private String name;   // reference field
    private int age;       // primitive field

    Person(String aName, int aAge) {
        name = aName;
        age = aAge;
    }

    @Override
    public String toString() {
        String decoratedName = "My name is " + name +
                " and I am " + age + " years old.";
        return decoratedName;
    }
}

public class StackAndHeap {
    public static void main(String[] args) {
        int x = 0;
        Person joeBloggs = new Person("Joe Bloggs", 23);
        System.out.println(x);
        System.out.println(joeBloggs.toString());
    }
}
```

### Stack and heap for that code

```mermaid
block-beta
    columns 5
    st["Stack (for this thread)"] space ht["The Heap"] space pt["String Pool"]
    space space P["Person object<br/>name<br/>age: 23"] space n1["#quot;Joe Bloggs#quot;"]
    ts["Frame for method toString()"] space space space n2["#quot;My name is #quot;"]
    dn["decoratedName"] space space space n3["#quot; and I am #quot;"]
    pl["Frame for method println()"] space space space n4["#quot; years old.#quot;"]
    mn["Frame for method main()"] space space space space
    args["args"] space SA["String[] object<br/>length: 0"] space space
    x["x: 0"] space space space space
    jb["joeBloggs"] space space space space
    space space n5["#quot;My name is Joe Bloggs and<br/>I am 23 years old.#quot;"] space space

    jb --> P
    args -.-> SA
    P --> n1
    dn --> n5

    classDef title fill:none,stroke:none,font-weight:bold
    classDef frame fill:none,stroke:none
    class st,ht,pt title
    class ts,mn frame
    style dn stroke:#5b9bd5,stroke-width:3px
```

Step by step:

1. `main()` gets a frame holding `args`, `x` and `joeBloggs`.
2. `new Person(...)` creates the object on the heap, and `joeBloggs` points to it.
3. The object's `name` points to `"Joe Bloggs"` in the **String Pool**, where string literals are shared.
4. `toString()` builds a new string, referenced by `decoratedName`.

**Two corrections to the book's figure:**

- A string joined at runtime is an **ordinary heap object**, not a String Pool entry. It is shown outside the pool here.
- With `println(joeBloggs.toString())`, `toString()` finishes **before** `println()` starts, so their frames are not stacked together. They would be with `println(joeBloggs)`, where `println()` calls `toString()` itself.

### Call-by-value

Java **always passes a copy**. For a primitive it copies the value. For an object it copies the reference, **not the object**.

Think of the reference as a house address written on paper. Passing it gives the method a photocopy. The method can repaint the house, but writing a new address on its photocopy does not change your paper.

```java
public class CallByValue {
    static class Person {
        private String name;
        Person(String name) { this.name = name; }
        String getName() { return name; }
        void setName(String name) { this.name = name; }
    }

    public static void main(String[] args) {
        int age = 20;
        Person john = new Person("John");

        change(john, age);
        System.out.println(john.getName() + " " + age);

        reassign(john);
        System.out.println(john.getName());
    }

    static void change(Person adult, int age) {
        age = 90;                 // changes only the local copy
        adult.setName("Michael"); // changes the shared object
    }

    static void reassign(Person adult) {
        adult = new Person("Sara"); // repoints only the local copy
    }
}
```

Output:

```text
Michael 20
Michael
```

- `age` stays 20 because only the copy changed.
- The name becomes `Michael` because both references point to one object.
- `reassign()` has no visible effect because it only repoints its own copy.

### Before change() is called

```mermaid
flowchart LR
    subgraph S["Stack"]
        M["main() frame<br/>age = 20, john"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name, age = 20"]
        subgraph SP["String Pool"]
            J["John"]
        end
    end
    M -->|john| O
    O -->|name| J
```

### Entering change()

```mermaid
flowchart LR
    subgraph S["Stack"]
        C["change() frame<br/>age = 20, adult"]
        M["main() frame<br/>age = 20, john"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name, age = 20"]
        subgraph SP["String Pool"]
            J["John"]
        end
    end
    M -->|john| O
    C -.->|adult| O
    O -->|name| J
```

The new frame has its own `age` and `adult`. Both `john` and `adult` point to the **same object**.

### Just before change() returns

```mermaid
flowchart LR
    subgraph S["Stack"]
        C["change() frame<br/>age = 90, adult"]
        M["main() frame<br/>age = 20, john"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name, age = 20"]
        subgraph SP["String Pool"]
            J["John"]
            K["Michael"]
        end
    end
    M -->|john| O
    C -.->|adult| O
    O -->|name| K
```

The copy of `age` is now 90, and the shared object's `name` points to `"Michael"`.

### After change() returns

```mermaid
flowchart LR
    subgraph S["Stack"]
        M["main() frame<br/>age = 20, john"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name, age = 20"]
        subgraph SP["String Pool"]
            J["John"]
            K["Michael"]
        end
    end
    M -->|john| O
    O -->|name| K
```

The frame for `change()` is gone, along with its copies. The change to the object stays.

**Correction:** the book says `"John"` can now be garbage collected. As a literal, it normally stays in the pool while its class remains loaded.

### Escaping references

`private` stops outside code from naming a field. It does **not** stop that code from changing the object the field points to, if it has another reference to it. That is an **escaping reference**.

```java
public class Escaping {
    static class Person {
        private final StringBuilder name;
        Person(StringBuilder name) { this.name = name; }
        StringBuilder getName() { return name; }
    }

    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder("Dan");
        Person p = new Person(sb);

        sb.append("Dan");                 // change from outside
        System.out.println(p.getName());

        StringBuilder sb2 = p.getName();
        sb2.append("Dan");                // change through the getter
        System.out.println(p.getName());
    }
}
```

Output:

```text
DanDan
DanDanDan
```

`Person` offers no setter, yet its name changed twice.

### Escaping on the way in

```mermaid
flowchart LR
    subgraph S["Stack"]
        M["main() frame<br/>p, sb"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name"]
        B["StringBuilder<br/>Dan"]
    end
    M -->|p| O
    M -->|sb| B
    O -->|name| B
```

The constructor stores the caller's reference, so `sb` and `name` are the same object.

### Escaping on the way out

```mermaid
flowchart LR
    subgraph S["Stack"]
        M["main() frame<br/>p, sb, sb2"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name"]
        B["StringBuilder<br/>DanDan"]
    end
    M -->|p| O
    M -->|sb| B
    M -->|sb2| B
    O -->|name| B
```

`getName()` returns the field's own reference, so `sb2` is a third way to reach the same object.

### Defensive copying

Copy the mutable object **when it comes in** and **when it goes out**.

```java
public class Defensive {
    static class Person {
        private final StringBuilder name;

        Person(StringBuilder name) {
            this.name = new StringBuilder(name.toString()); // copy in
        }

        StringBuilder getName() {
            return new StringBuilder(name.toString());      // copy out
        }
    }

    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder("Dan");
        Person p = new Person(sb);

        sb.append("Dan");
        System.out.println(p.getName());

        StringBuilder sb2 = p.getName();
        sb2.append("Dan");
        System.out.println(p.getName());
    }
}
```

Output:

```text
Dan
Dan
```

### Stack and heap after the fix

```mermaid
flowchart LR
    subgraph S["Stack"]
        M["main() frame<br/>p, sb, sb2"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name"]
        B1["1: DanDan"]
        B2["2: Dan"]
        B3["3: Dan (temporary)"]
        B4["4: DanDan"]
        B5["5: Dan (temporary)"]
    end
    M -->|p| O
    M -->|sb| B1
    O -->|name| B2
    M -->|sb2| B4
```

| Object | Created by | Reachable through |
|---|---|---|
| 1 | `new StringBuilder("Dan")` in `main()` | `sb` |
| 2 | Copy in the constructor | `name` |
| 3 | First `getName()`, for printing | Nothing afterwards |
| 4 | Second `getName()` | `sb2` |
| 5 | Third `getName()`, for printing | Nothing afterwards |

Objects 3 and 5 become garbage.

### Going further: collections

*Not in the figures, but a common interview follow-up.* Lists are mutable too. `List.copyOf` takes a copy that cannot be modified.

```java
import java.util.ArrayList;
import java.util.List;

public class Team {
    record Squad(List<String> members) {
        Squad {
            members = List.copyOf(members); // unmodifiable copy
        }
    }

    public static void main(String[] args) {
        List<String> names = new ArrayList<>(List.of("Ana", "Ben"));
        Squad squad = new Squad(names);

        names.add("Cal");
        System.out.println(squad.members());

        try {
            squad.members().add("Dee");
        } catch (UnsupportedOperationException e) {
            System.out.println("cannot modify");
        }
    }
}
```

Output:

```text
[Ana, Ben]
cannot modify
```

The copy is **shallow**: if the elements themselves are mutable, they are still shared.

### Summary

- Local variables are on the stack; objects and their fields are on the heap.
- Only concrete classes can be instantiated.
- Java is always call-by-value.
- An immutable type such as `String` is safe to share.
- Copy mutable objects on the way in and on the way out.

## Zooming In on the Heap Space

### The big idea

Most objects die young. A loop variable's object or a temporary string is often useless moments after it is created. So the heap is split by **age**: new objects go to one area that is cleaned often and cheaply, and long-lived objects move to another that is cleaned rarely.

### Live objects and GC roots

An object is **live** if it can be reached by following references from a **GC root**. Anything unreachable is **garbage**.

Common GC roots:

- local variables on thread stacks
- active threads
- static variables
- JNI references held for native code

```mermaid
flowchart LR
    R["GC root<br/>(local variable)"] --> A["Object A<br/>live"] --> B["Object B<br/>live"]
    C["Object C<br/>garbage"] --> D["Object D<br/>garbage"]
```

C refers to D, but no root reaches C, so **both** are garbage.

#### Try it

```java
import java.lang.ref.WeakReference;

public class Reachability {
    public static void main(String[] args) {
        Object kept = new Object();
        Object dropped = new Object();

        // weak references let us watch objects without keeping them alive
        WeakReference<Object> watchKept = new WeakReference<>(kept);
        WeakReference<Object> watchDropped = new WeakReference<>(dropped);

        dropped = null;   // no GC root can reach that object now
        System.gc();      // request a collection (not guaranteed)

        System.out.println("kept alive:    " + (watchKept.get() != null));
        System.out.println("dropped alive: " + (watchDropped.get() != null));
        System.out.println(kept != null);   // keeps 'kept' in use until here
    }
}
```

Output in my run on OpenJDK 21:

```text
kept alive:    true
dropped alive: false
true
```

### The heap generations

```mermaid
flowchart LR
    subgraph H["Heap"]
        subgraph Y["Young generation"]
            E["Eden<br/>new objects"]
            S0["Survivor S0"]
            S1["Survivor S1"]
        end
        O["Old generation (tenured)<br/>long-lived objects"]
    end
    E --> S0
    S0 <--> S1
    S1 --> O
```

| Space | Holds | Cleaned by |
|---|---|---|
| Eden | Newly created objects | Minor GC |
| S0 and S1 | Objects that survived at least one minor GC | Minor GC |
| Old generation | Long-lived objects | Major GC, when it fills |

- The two survivor spaces are the same size.
- One is always kept empty, ready to receive survivors.

### The minor GC algorithm

A minor GC runs when eden has no room for a new object. In my own words:

```text
target = the empty survivor space
source = the other survivor space

for each live object in eden:
    copy to target, age = 1

for each live object in source:
    age = age + 1
    if age >= tenuring threshold:
        move to old generation
    else:
        copy to target

clear eden and source      // whatever is left is garbage
allocate the new object in eden
swap target and source for next time
```

**Why copy?** Only live objects are touched. Clearing the rest costs almost nothing, and the survivors end up packed together with no gaps.

### Minor GC with S0 as the target

```mermaid
flowchart LR
    E["Eden"] -->|"live, age = 1"| S0["S0 (target)"]
    S1["S1 (source)"] -->|"young survivors, age + 1"| S0
    S1 -->|"old enough"| T["Old generation"]
```

### Minor GC with S1 as the target

The next run swaps the roles.

```mermaid
flowchart LR
    E["Eden"] -->|"live, age = 1"| S1["S1 (target)"]
    S0["S0 (source)"] -->|"young survivors, age + 1"| S1
    S0 -->|"old enough"| T["Old generation"]
```

### Worked example

In the diagrams below, **green** is live, **red** is garbage and **blue** is newly allocated. The number after a letter is the object's age.

### Before minor GC 1

```mermaid
flowchart TB
    subgraph E["Eden"]
        direction LR
        n1["A"] ~~~ n2["B"] ~~~ n3["C"] ~~~ n4["D"] ~~~ n5["E"] ~~~ n6["F"] ~~~ n7["G"]
    end
    subgraph A["S0"]
        direction LR
        n8["empty"]
    end
    subgraph B["S1"]
        direction LR
        n9["empty"]
    end
    subgraph T["Old generation (tenured)"]
        direction LR
        n10["empty"]
    end
    E ~~~ A ~~~ B ~~~ T
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class n1,n4,n7 dead
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class n2,n3,n5,n6 live
    classDef free fill:none,stroke-dasharray:4
    class n8,n9,n10 free
```

The JVM wants to create object **H**, but eden has no room. A, D and G are garbage.

### After minor GC 1

```mermaid
flowchart TB
    subgraph E["Eden"]
        direction LR
        n1["H"]
    end
    subgraph A["S0 (target)"]
        direction LR
        n2["B 1"] ~~~ n3["C 1"] ~~~ n4["E 1"] ~~~ n5["F 1"]
    end
    subgraph B["S1"]
        direction LR
        n6["empty"]
    end
    subgraph T["Old generation (tenured)"]
        direction LR
        n7["empty"]
    end
    E ~~~ A ~~~ B ~~~ T
    classDef new fill:#9cc3e6,stroke:#2f5d8a,color:#000
    class n1 new
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class n2,n3,n4,n5 live
    classDef free fill:none,stroke-dasharray:4
    class n6,n7 free
```

B, C, E and F are copied to S0 with age 1. Eden is cleared and H is allocated.

### Before minor GC 2

```mermaid
flowchart TB
    subgraph E["Eden"]
        direction LR
        n1["H"] ~~~ n2["I"] ~~~ n3["J"] ~~~ n4["K"] ~~~ n5["L"] ~~~ n6["M"]
    end
    subgraph A["S0 (source)"]
        direction LR
        n7["B 1"] ~~~ n8["C 1"] ~~~ n9["E 1"] ~~~ n10["F 1"]
    end
    subgraph B["S1 (target)"]
        direction LR
        n11["empty"]
    end
    subgraph T["Old generation (tenured)"]
        direction LR
        n12["empty"]
    end
    E ~~~ A ~~~ B ~~~ T
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class n1,n5,n6,n7 dead
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class n2,n3,n4,n8,n9,n10 live
    classDef free fill:none,stroke-dasharray:4
    class n11,n12 free
```

The JVM wants to create **N**. H, L, M and B are now garbage.

### After minor GC 2

```mermaid
flowchart TB
    subgraph E["Eden"]
        direction LR
        n1["N"]
    end
    subgraph A["S0 (source)"]
        direction LR
        n2["empty"]
    end
    subgraph B["S1 (target)"]
        direction LR
        n3["C 2"] ~~~ n4["E 2"] ~~~ n5["F 2"] ~~~ n6["I 1"] ~~~ n7["J 1"] ~~~ n8["K 1"]
    end
    subgraph T["Old generation (tenured)"]
        direction LR
        n9["empty"]
    end
    E ~~~ A ~~~ B ~~~ T
    classDef new fill:#9cc3e6,stroke:#2f5d8a,color:#000
    class n1 new
    classDef free fill:none,stroke-dasharray:4
    class n2,n9 free
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class n3,n4,n5,n6,n7,n8 live
```

C, E and F move to S1 and become age 2. I, J and K arrive from eden with age 1.

### Objects move to the old generation

```mermaid
flowchart TB
    subgraph E["Eden"]
        direction LR
        n1["X"]
    end
    subgraph A["S0 (target)"]
        direction LR
        n2["J 14"] ~~~ n3["P 8"] ~~~ n4["S 3"]
    end
    subgraph B["S1 (source)"]
        direction LR
        n5["empty"]
    end
    subgraph T["Old generation (tenured)"]
        direction LR
        n6["E 15"] ~~~ n7["F 15"]
    end
    E ~~~ A ~~~ B ~~~ T
    classDef new fill:#9cc3e6,stroke:#2f5d8a,color:#000
    class n1 new
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class n2,n3,n4,n6,n7 live
    classDef free fill:none,stroke-dasharray:4
    class n5 free
```

Many collections later, E and F reach age 15, the default threshold, and are moved to the old generation. Minor GCs no longer copy them. J, P and S are still young enough to stay.

### Watch it happen

This program keeps a few arrays and throws thousands away:

```java
import java.util.ArrayList;
import java.util.List;

public class MinorGc {
    public static void main(String[] args) {
        List<byte[]> longLived = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            longLived.add(new byte[10 * 1024]);       // stays reachable
        }
        for (int i = 0; i < 2_000; i++) {
            byte[] shortLived = new byte[100 * 1024]; // garbage right away
        }
        System.out.println("Kept " + longLived.size() + " arrays");
    }
}
```

Run it with a small heap, the simple serial collector and GC logging:

```bash
javac MinorGc.java
java -Xms20m -Xmx20m -Xmn10m -XX:+UseSerialGC -Xlog:gc,gc+heap=debug,gc+age=trace MinorGc
```

Lines picked from my run (timestamps removed, and your numbers will differ):

```text
GC(0) DefNew: 8130K(9216K)->281K(9216K) Eden: 8130K(8192K)->0K(8192K) From: 0K(1024K)->281K(1024K)
GC(0) Pause Young (Allocation Failure) 8M->1M(19M) 1.101ms
GC(1) - age   2:     288056 bytes,     288056 total
```

- `Eden ... ->0K`: eden is emptied.
- `From`: the survivor space now holds what survived.
- `age 2`: the same data survived a second collection.
- `Allocation Failure`: the normal reason for a minor GC, not an error.

### JVM flags

| Flag | Meaning | Default |
|---|---|---|
| `-Xms`, `-Xmx` | Initial and maximum heap size | Depends on the machine |
| `-Xmn` | Young generation size | Set by the JVM |
| `-XX:NewSize`, `-XX:MaxNewSize` | Initial and maximum young size | Set by the JVM |
| `-XX:NewRatio=3` | Old to young is 3:1, so young is 25% of the heap | 2 |
| `-XX:SurvivorRatio=6` | Eden is 6 times one survivor, so each survivor is 1/8 of young | 8 |
| `-XX:MaxTenuringThreshold` | Highest age before promotion (0 to 16) | 15 |
| `-XX:PretenureSizeThreshold` | Larger objects go straight to old | 0 (off) |

The book suggests keeping the young generation at 25% to 33% of the heap. Treat that as a starting point and measure your own application.

### What to know beyond the book

- **G1 is usually the default** since Java 9. It splits the heap into many small regions, each acting as eden, survivor or old. The generations still exist, but not as three solid blocks.
- **Promotion can happen early.** If a survivor space fills up, objects move to the old generation before reaching the maximum age.
- **`MaxTenuringThreshold=16`** means "never promote by age". OpenJDK 21 rejects anything higher, although the book speaks of any value above 15.
- **`PretenureSizeThreshold`** works with the serial collector, not with G1.
- **Eden gaps:** the book mentions fragmentation in eden. HotSpot's copying collectors empty eden and allocate in order, so this is not normally the trigger.

### Summary

- The heap has a **young generation** (eden, S0, S1) and an **old generation**.
- New objects start in eden.
- A **minor GC** copies live objects to the empty survivor space and clears the rest.
- Survivors age, and old enough ones are **promoted**.
- A **major GC** cleans the old generation and costs more.