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

## Detail about the Heap Space

### The big idea

Most objects die young. A loop variable's object or a temporary string is often useless moments after it is created. So the heap is split by **age**: new objects go to one area that is cleaned often and cheaply, and long-lived objects move to another that is cleaned rarely.

### Live objects and GC roots

An object is **live** if it can be reached by following references from a **GC root**. Anything unreachable is **garbage**.

Common GC roots:

- local variables on thread stacks
- active threads
- static variables
- JNI references held for native code

```{figure} image/java-memory-model/gc-roots-live-objects.svg
:alt: GC roots and live objects
:width: 800px
:align: center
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

Output:

```text
kept alive:    true
dropped alive: false
true
```

### The heap generations

```{figure} image/java-memory-model/heap-generations.svg
:alt: Heap generations
:width: 600px
:align: center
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

```{figure} image/java-memory-model/minor_gc_with_s0_as_the_target.svg
:alt: Minor GC with S0 as the target
:width: 600px
:align: center
```

### Minor GC with S1 as the target

The next run swaps the roles.

```{figure} image/java-memory-model/minor_gc_with_s1_as_the_target.svg
:alt: Minor GC with S0 as the target
:width: 600px
:align: center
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
- **`PretenureSiz eThreshold`** works with the serial collector, not with G1.
- **Eden gaps:** the book mentions fragmentation in eden. HotSpot's copying collectors empty eden and allocate in order, so this is not normally the trigger.

### Summary

- The heap has a **young generation** (eden, S0, S1) and an **old generation**.
- New objects start in eden.
- A **minor GC** copies live objects to the empty survivor space and clears the rest.
- Survivors age, and old enough ones are **promoted**.
- A **major GC** cleans the old generation and costs more.

## Freeing Memory with Garbage Collection

### The big idea

Memory that is no longer needed must be freed, or the application eventually runs out. In Java the **garbage collector (GC)** does this for you, in two phases:

1. **Mark:** find the objects that are still reachable.
2. **Sweep:** reclaim the space used by everything else.

### When is an object eligible for GC?

An object is **eligible** when it cannot be reached from a **GC root**, directly or through other objects. Local variables on a stack are the most familiar roots; static variables and active threads are others.

The simplest case:

```java
Object o = new Object();
System.out.println(o);
o = null;                 // nothing refers to the object any more
```

"Eligible" does not mean "removed now". The collector decides when to run.

#### A trickier case

```java
import java.lang.ref.WeakReference;
import java.util.Arrays;
import java.util.List;

public class Eligibility {
    static class Person { }

    static void report(String step, WeakReference<?> first) {
        System.gc(); // a request, not a guarantee
        System.out.println(step + ": first Person alive = " + (first.get() != null));
    }

    public static void main(String[] args) {
        Person p1 = new Person();                              // 1
        Person p2 = new Person();                              // 2
        Person p3 = new Person();                              // 3
        List<Person> persons = Arrays.asList(p1, p2, p3);      // 4
        WeakReference<Person> watch = new WeakReference<>(p1); // only observes

        p1 = null;                                             // 5
        report("after line 5", watch);
        System.out.println("list size = " + persons.size());

        persons = null;                                        // 6
        report("after line 6", watch);
    }
}
```

Output from my run on OpenJDK 21:

```text
after line 5: first Person alive = true
list size = 3
after line 6: first Person alive = false
```

#### After line 4

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1"]
        v2["p2"]
        v3["p3"]
        vl["persons"]
    end
    subgraph H["Heap"]
        A["Person 1"]
        B["Person 2"]
        C["Person 3"]
        L["List object"]
    end
    v1 --> A
    v2 --> B
    v3 --> C
    vl --> L
    L --> A
    L --> B
    L --> C
```

#### After line 5

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1 = null"]
        v2["p2"]
        v3["p3"]
        vl["persons"]
    end
    subgraph H["Heap"]
        A["Person 1"]
        B["Person 2"]
        C["Person 3"]
        L["List object"]
    end
    v2 --> B
    v3 --> C
    vl --> L
    L --> A
    L --> B
    L --> C
```

`p1` no longer points to Person 1, but the list still does. **Nothing is eligible.**

#### After line 6

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1 = null"]
        v2["p2"]
        v3["p3"]
        vl["persons = null"]
    end
    subgraph H["Heap"]
        A["Person 1"]
        B["Person 2"]
        C["Person 3"]
        L["List object"]
    end
    v2 --> B
    v3 --> C
    L --> A
    L --> B
    L --> C
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class B,C live
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class A,L dead
```

Now no root reaches the list, so the **list and Person 1** are garbage (red). Persons 2 and 3 are still held by `p2` and `p3`.

### Marking

Each object has a **mark**: 0 means not yet found, 1 means reachable. The collector starts at the roots and follows every reference. These figures show the state after line 5, with the list still in use.

#### Before marking

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1 = null"]
        v2["p2"]
        v3["p3"]
        vl["persons"]
    end
    subgraph H["Heap"]
        A["Person 1<br/>mark = 0"]
        B["Person 2<br/>mark = 0"]
        C["Person 3<br/>mark = 0"]
        L["List object<br/>mark = 0"]
    end
    v2 --> B
    v3 --> C
    vl --> L
    L --> A
    L --> B
    L --> C
```

##### Step one, direct references

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1 = null"]
        v2["p2"]
        v3["p3"]
        vl["persons"]
    end
    subgraph H["Heap"]
        A["Person 1<br/>mark = 0"]
        B["Person 2<br/>mark = 1"]
        C["Person 3<br/>mark = 1"]
        L["List object<br/>mark = 1"]
    end
    v2 --> B
    v3 --> C
    vl --> L
    L --> A
    L --> B
    L --> C
```

Person 1 has no direct root reference, so it is not marked **yet**.

#### After following every reference

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        v1["p1 = null"]
        v2["p2"]
        v3["p3"]
        vl["persons"]
    end
    subgraph H["Heap"]
        A["Person 1<br/>mark = 1"]
        B["Person 2<br/>mark = 1"]
        C["Person 3<br/>mark = 1"]
        L["List object<br/>mark = 1"]
    end
    v2 --> B
    v3 --> C
    vl --> L
    L --> A
    L --> B
    L --> C
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class A,B,C,L live
```

The list leads to Person 1, so all four objects survive.

#### Stop-the-world

If your program changed references while the GC was marking, a live object could be missed and deleted. The simple solution is to **pause all application threads**, called **stop-the-world**. Modern collectors do much of their marking while the application runs, and pause only for short steps.

### Reference counting and islands of isolation

Another idea is to count the references to each object and delete it when the count reaches 0. Java's collectors do **not** work this way, and this example shows why.

```java
import java.lang.ref.WeakReference;

public class Island {
    static class Nest {
        private Nest nest;
        void setNest(Nest nest) { this.nest = nest; }
    }

    public static void main(String[] args) {
        Nest n1 = new Nest();   // 1
        Nest n2 = new Nest();   // 2
        n1.setNest(n2);         // 3
        n2.setNest(n1);         // 4

        WeakReference<Nest> watch = new WeakReference<>(n1);

        n1 = null;              // 5
        n2 = null;              // 6
        System.gc();

        System.out.println("island still alive = " + (watch.get() != null));
    }
}
```

```text
island still alive = false
```

#### After line 4

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        n1["n1"]
        n2["n2"]
    end
    subgraph H["Heap"]
        X["Nest object 1<br/>count = 2"]
        Y["Nest object 2<br/>count = 2"]
    end
    n1 --> X
    n2 --> Y
    X -->|nest| Y
    Y -->|nest| X
```

Each object is referenced by a variable and by the other object.

#### After line 6

```mermaid
flowchart LR
    subgraph S["Stack: main() frame"]
        n1["n1 = null"]
        n2["n2 = null"]
    end
    subgraph H["Heap"]
        X["Nest object 1<br/>count = 1"]
        Y["Nest object 2<br/>count = 1"]
    end
    S ~~~ H
    X -->|nest| Y
    Y -->|nest| X
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class X,Y dead
```

Both counts are still 1, so reference counting would keep them forever: a **memory leak**. Marking starts at the roots, never reaches this **island**, and frees it.

### Sweeping

In the figures below, **green** is live, **red** is garbage, **blue** is new and a dashed box is free space. The memory holds 12 units.

#### Normal sweeping

Remove the unmarked objects and leave everything else where it is.

##### Before sweeping

```mermaid
flowchart TB
    subgraph R["Memory"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["B<br/>3 units"] ~~~ R3["C<br/>1 unit"] ~~~ R4["D<br/>2 units"] ~~~ R5["E<br/>3 units"] ~~~ R6["free<br/>2"]
    end
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5 live
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class R2,R4 dead
    classDef free fill:none,stroke-dasharray:5
    class R6 free
```

##### After sweeping

```mermaid
flowchart TB
    subgraph R["Memory"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["free<br/>3"] ~~~ R3["C<br/>1 unit"] ~~~ R4["free<br/>2"] ~~~ R5["E<br/>3 units"] ~~~ R6["free<br/>2"]
    end
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5 live
    classDef free fill:none,stroke-dasharray:5
    class R2,R4,R6 free
```

It is fast, but the free space is now in pieces.

#### Fragmentation

##### Small objects fit in the gaps

```mermaid
flowchart TB
    subgraph R["Memory"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["F<br/>2 units"] ~~~ R3["free<br/>1"] ~~~ R4["C<br/>1 unit"] ~~~ R5["G<br/>2 units"] ~~~ R6["E<br/>3 units"] ~~~ R7["free<br/>2"]
    end
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R4,R6 live
    classDef new fill:#9cc3e6,stroke:#2f5d8a,color:#000
    class R2,R5 new
    classDef free fill:none,stroke-dasharray:5
    class R3,R7 free
```

##### A large object arrives

Starting again from Figure 4.10, we need 4 units for object H.

```mermaid
flowchart TB
    subgraph R["Waiting to be allocated"]
        direction LR
        R1["H<br/>4 units"]
    end
    subgraph S["Memory: 7 units free"]
        direction LR
        S2["A<br/>1 unit"] ~~~ S3["free<br/>3"] ~~~ S4["C<br/>1 unit"] ~~~ S5["free<br/>2"] ~~~ S6["E<br/>3 units"] ~~~ S7["free<br/>2"]
    end
    R ~~~ S
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class S2,S4,S6 live
    classDef new fill:#9cc3e6,stroke:#2f5d8a,color:#000
    class R1 new
    classDef free fill:none,stroke-dasharray:5
    class S3,S5,S7 free
```

##### It does not fit

```mermaid
flowchart TB
    subgraph R["Memory: the largest gap is only 3 units"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["free 3<br/>too small"] ~~~ R3["C<br/>1 unit"] ~~~ R4["free 2<br/>too small"] ~~~ R5["E<br/>3 units"] ~~~ R6["free 2<br/>too small"]
    end
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5 live
    classDef free fill:none,stroke-dasharray:5
    class R2,R4,R6 free
```

There are 7 free units, but not 4 **next to each other**. If the collector cannot fix this, the result is `OutOfMemoryError`.

#### Sweeping with compacting

Sweep, then slide the survivors together.

```mermaid
flowchart TB
    subgraph R["Step 1: sweep"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["free<br/>3"] ~~~ R3["C<br/>1 unit"] ~~~ R4["free<br/>2"] ~~~ R5["E<br/>3 units"] ~~~ R6["free<br/>2"]
    end
    subgraph S["Step 2: compact"]
        direction LR
        S7["A<br/>1 unit"] ~~~ S8["C<br/>1 unit"] ~~~ S9["E<br/>3 units"] ~~~ S10["free<br/>7"]
    end
    R ~~~ S
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5,S7,S8,S9 live
    classDef free fill:none,stroke-dasharray:5
    class R2,R4,R6,S10 free
```

One large free block remains. The cost is the time spent moving objects and updating the references to them.

#### Sweeping with copying

Use two regions. Copy the survivors to the empty one, then clear the first one completely.

##### Before copying

```mermaid
flowchart TB
    subgraph R["Region 1"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["B<br/>3 units"] ~~~ R3["C<br/>1 unit"] ~~~ R4["D<br/>2 units"] ~~~ R5["E<br/>3 units"] ~~~ R6["free<br/>2"]
    end
    subgraph S["Region 2 (empty)"]
        direction LR
        S7["free<br/>12"]
    end
    R ~~~ S
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5 live
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class R2,R4 dead
    classDef free fill:none,stroke-dasharray:5
    class R6,S7 free
```

##### After copying

```mermaid
flowchart TB
    subgraph R["Region 1"]
        direction LR
        R1["A<br/>1 unit"] ~~~ R2["B<br/>3 units"] ~~~ R3["C<br/>1 unit"] ~~~ R4["D<br/>2 units"] ~~~ R5["E<br/>3 units"] ~~~ R6["free<br/>2"]
    end
    subgraph S["Region 2"]
        direction LR
        S7["A<br/>1 unit"] ~~~ S8["C<br/>1 unit"] ~~~ S9["E<br/>3 units"] ~~~ S10["free<br/>7"]
    end
    R ~~~ S
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class R1,R3,R5,S7,S8,S9 live
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    class R2,R4 dead
    classDef free fill:none,stroke-dasharray:5
    class R6,S10 free
```

##### Region 1 cleared

```mermaid
flowchart TB
    subgraph R["Region 1 (now empty)"]
        direction LR
        R1["free<br/>12"]
    end
    subgraph S["Region 2"]
        direction LR
        S2["A<br/>1 unit"] ~~~ S3["C<br/>1 unit"] ~~~ S4["E<br/>3 units"] ~~~ S5["free<br/>7"]
    end
    R ~~~ S
    classDef live fill:#b7e1a1,stroke:#4a7a32,color:#000
    class S2,S3,S4 live
    classDef free fill:none,stroke-dasharray:5
    class R1,S5 free
```

| Method | Speed | Fragmentation | Extra memory |
|---|---|---|---|
| Normal sweep | Fast | Yes | No |
| Compacting | Slowest | No | No |
| Copying | Fast when few objects survive | No | Yes |

### Generational GC

Most objects die young, so it pays to collect the **young generation** often and the old generation rarely.

An old object may still refer to a young one. The collector records these references in a **remembered set**, so it does not have to scan the whole old generation during a young collection.

```mermaid
flowchart LR
    R["GC roots"] --> Y
    RS["Remembered set"] --> Y
    O["Old generation"] -.->|references recorded| RS
    Y["Young generation<br/>collected often"]
```

### The garbage collectors

**G1 is the default.** From JDK 27 it is chosen in all environments. Earlier versions could choose Serial on small machines. CMS, described in the book, was removed in Java 14.

| Collector | How it works | Good for | Flag |
|---|---|---|---|
| **Serial** | One GC thread, stop-the-world | Small programs, one core | `-XX:+UseSerialGC` |
| **Parallel** | Many GC threads, stop-the-world | Throughput, batch jobs | `-XX:+UseParallelGC` |
| **G1** (default) | Heap split into regions; collects the most garbage first | General use | `-XX:+UseG1GC` |
| **ZGC** | Almost all work runs with the program | Very short pauses, large heaps | `-XX:+UseZGC` |

In the diagrams below, **red** means the application is **paused** and **green** means it **keeps running**.

Think of cleaning a restaurant:

- **Serial:** close the restaurant and let one cleaner work.
- **Parallel:** close it and let a whole team work.
- **G1:** clean the dirtiest tables first, a few at a time.
- **ZGC:** move guests to clean tables without closing at all.

#### Serial GC

One thread does all the GC work while every application thread waits.

```mermaid
flowchart LR
    A["App runs"] --> B["Pause:<br/>1 GC thread"] --> C["App runs"]
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class A,C run
    class B stop
```

- **Young generation:** copies survivors.
- **Old generation:** mark, sweep and compact.
- **Good:** very little memory and CPU overhead.
- **Bad:** pauses grow as the live data grows.
- **Use it for:** command-line tools, small containers, small heaps.
- **From JDK 27:** you only get Serial if you ask for it.

```bash
java -XX:+UseSerialGC -jar app.jar
```

#### Parallel GC

The same idea as Serial, but **several threads** share the work, so each pause is shorter.

```mermaid
flowchart LR
    A["App runs"] --> T1["GC thread 1"] --> C["App runs"]
    A --> T2["GC thread 2"] --> C
    A --> T3["GC thread 3"] --> C
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class A,C run
    class T1,T2,T3 stop
```

- **Goal:** the highest **throughput**, which is the share of time spent on your program rather than on GC.
- **Bad:** the whole application still stops, sometimes for long on a large heap.
- **Use it for:** batch jobs and reports, where total run time matters more than any single pause.
- **Default:** in Java 8 on server-class machines.

| Flag | Meaning |
|---|---|
| `-XX:ParallelGCThreads=4` | Number of GC threads |
| `-XX:MaxGCPauseMillis=500` | Pause time goal (not a guarantee) |
| `-XX:GCTimeRatio=99` | Throughput goal: about 1% of time in GC (the default) |

#### G1 GC (Garbage First)

G1 is the **default collector**. It cuts the heap into many **equal-sized regions** (1 MB to 32 MB, chosen by the JVM). Each region plays one role at a time, and the role can change.

```mermaid
flowchart TB
    subgraph H["G1 heap"]
        direction TB
        subgraph R1[" "]
            direction LR
            a["Eden"] ~~~ b["Old"] ~~~ c["Free"] ~~~ d["Survivor"]
        end
        subgraph R2[" "]
            direction LR
            e["Old"] ~~~ f["Eden"] ~~~ g["Humongous"] ~~~ h["Free"]
        end
        R1 ~~~ R2
    end
    classDef young fill:#ffe0a3,stroke:#8a6000,color:#000
    classDef old fill:#cfe2f3,stroke:#2f5d8a,color:#000
    classDef big fill:#d9c2f0,stroke:#5b3b82,color:#000
    classDef free fill:none,stroke-dasharray:5
    class a,d,f young
    class b,e old
    class g big
    class c,h free
```

A **humongous** object is one at least half a region in size. It gets one or more regions of its own.

**The G1 cycle:**

```mermaid
flowchart LR
    Y["Young collections<br/>pause"] -->|old space filling| M["Concurrent marking<br/>app runs"]
    M --> RC["Remark and cleanup<br/>short pauses"]
    RC --> X["Mixed collections<br/>young + some old"]
    X --> Y
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class M run
    class Y,RC,X stop
```

1. **Young collections** copy live objects out of Eden and survivor regions.
2. When the heap is filling (by default around 45% occupancy, then adjusted automatically), G1 **marks concurrently**.
3. Marking shows how much garbage each old region holds.
4. **Mixed collections** then clean young regions plus the old regions with the most garbage.

Copying live objects out of a region also **compacts** the heap. If G1 cannot free memory fast enough, it falls back to a slow **full GC**.

| Flag | Meaning |
|---|---|
| `-XX:MaxGCPauseMillis=200` | Pause time goal (200 ms is the default) |
| `-XX:G1HeapRegionSize=8m` | Region size |
| `-XX:InitiatingHeapOccupancyPercent=45` | Starting point for concurrent marking |
| `-XX:+UseStringDeduplication` | Let equal strings share their character data |

A lower pause goal means G1 does less per pause, so it collects more often.

#### ZGC (Z Garbage Collector)

ZGC does marking **and moving** while the application runs. Its pauses are typically **under 1 ms** (the book says 10 ms) and do not grow with the heap size.

From JDK 24, ZGC is **generational only**. It collects young objects often (**minor** collections) and the whole heap less often (**major** collections). The cycle below is applied to each generation.

```mermaid
flowchart TB
    P1["Pause:<br/>mark start"] --> M["Concurrent<br/>mark"]
    M --> P2["Pause:<br/>mark end"]
    P2 --> S["Concurrent<br/>select regions"]
    S --> P3["Pause:<br/>relocate start"]
    P3 --> R["Concurrent<br/>relocate"]
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class M,S,R run
    class P1,P2,P3 stop
```

Young generation phases from a generational run on JDK 21, with a 64 MB heap (`Y:` means young):

```text
GC(0) Y: Pause Mark Start (Major) 0.013ms
GC(0) Y: Concurrent Mark 2.424ms
GC(0) Y: Pause Mark End 0.011ms
GC(0) Y: Pause Relocate Start 0.010ms
GC(0) Y: Concurrent Relocate 0.810ms
```

**How can it move objects while the program uses them?**

- **Coloured references:** spare bits in each reference record its GC state.
- **Load barrier:** a tiny check each time a reference is read from the heap. If the object has moved, the barrier gives the new address and fixes the reference.

```mermaid
flowchart LR
    A["Read a reference"] --> B{{"Colour OK?"}}
    B -->|Yes| C["Use it"]
    B -->|No| D["Find the new address<br/>and fix the reference"]
    D --> C
```

- **Good:** very short pauses, from small heaps up to many terabytes.
- **Bad:** needs spare memory and CPU. If allocation outruns the collector, threads wait (**allocation stall**).
- **Use it for:** services where response time matters.
- **Needs:** a 64-bit JVM. Production-ready since Java 15.

```bash
java -XX:+UseZGC -Xmx4g -jar app.jar
```

**On JDK 21 and 22 only,** add `-XX:+ZGenerational` to get the generational mode.

`-Xmx` matters most: give ZGC enough headroom. `-XX:SoftMaxHeapSize=4g` asks it to try to stay below that size.

#### Shenandoah (not in the book)

Another low-pause collector that also moves objects while the application runs. It is enabled with `-XX:+UseShenandoahGC`, although some JDK builds do not include it.

#### CMS GC (removed, for history only)

**Concurrent Mark Sweep** was built to shorten pauses in the **old generation** by doing most of the work while the application ran.

```mermaid
flowchart TB
    A["1. Initial mark<br/>short pause"] --> B["2. Concurrent mark"]
    B --> C["3. Concurrent preclean"]
    C --> D["4. Remark<br/>short pause"]
    D --> E["5. Concurrent sweep"]
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class B,C,E run
    class A,D stop
```

1. **Initial mark:** mark the objects directly reachable from the roots.
2. **Concurrent mark:** follow references while the program runs.
3. **Concurrent preclean:** recheck references that changed.
4. **Remark:** pause to finish marking.
5. **Concurrent sweep:** free the garbage.

Its weaknesses:

- It **did not compact**, so the old generation became fragmented.
- It used CPU that the application could have used.
- If the old generation filled up before CMS finished (**concurrent mode failure**), the JVM fell back to a long, full stop-the-world collection.

It was deprecated in Java 9 and **removed in Java 14**. OpenJDK 21 will not start with its old flag:

```text
Unrecognized VM option 'UseConcMarkSweepGC'
```

Use G1 or ZGC instead.

#### Which one should you use?

```mermaid
flowchart TB
    S{{"Small heap or<br/>one core?"}} -->|Yes| SE["Try Serial"]
    S -->|No| L{{"Are very short<br/>pauses essential?"}}
    L -->|Yes| Z["Try ZGC"]
    L -->|No| T{{"Is total run time<br/>all that matters?"}}
    T -->|Yes| PA["Try Parallel"]
    T -->|No| G["Stay with G1"]
```

This is only a starting point. **Measure with your own application** before you change collectors.

### Watch the collectors work

```java
public class Churn {
    static Object sink;

    public static void main(String[] args) {
        for (int i = 0; i < 20_000; i++) {
            sink = new byte[100 * 1024]; // the previous array becomes garbage
        }
        System.out.println("done");
    }
}
```

```bash
javac Churn.java
java -Xms64m -Xmx64m -XX:+UseG1GC -Xlog:gc Churn
```

Change the flag to compare. My runs used JDK 21, so for ZGC I added `-XX:+ZGenerational` (not needed from JDK 23). One line from each of my runs (your numbers will differ):

```text
Serial:   Pause Young (Allocation Failure) 18M->1M(61M) 0.279ms
Parallel: Pause Young (Allocation Failure) 17M->1M(61M) 0.332ms
G1:       Pause Young (Normal) (G1 Evacuation Pause) 29M->1M(64M) 0.762ms
ZGC:      Allocation Stall (main) 5.716ms
```

`29M->1M(64M)` means 29 MB used before, 1 MB after, 64 MB heap. An **allocation stall** means the program had to wait because ZGC could not free memory fast enough on this tiny heap. This short test is **not** a fair benchmark.

### Monitoring GC

Know your application before choosing a collector.

| Metric | Meaning |
|---|---|
| Allocation rate | How fast objects are created |
| Heap population | How many objects are live, and their size |
| Mutation rate | How often references change |
| Object lifetime | How long objects survive |
| Mark, compaction and cycle time | Where the collector spends its time |

With too little heap, the GC runs more often and uses more CPU.

### Summary

- Objects are eligible for GC when **no root can reach them**.
- **Mark** finds live objects; **sweep** reclaims the rest.
- Sweeping can be **normal**, **compacting** or **copying**.
- **Generational** collectors focus on young objects.
- **G1** is the default; **ZGC** is for very short pauses; **CMS** no longer exists.
- Choose a collector by measuring **throughput**, **pause time** and **memory use**.

## Zooming in on the Metaspace

### What is the Metaspace?

The **Metaspace** is an area of **native memory**, outside the heap, where the JVM keeps **class metadata**: its internal description of each loaded class.

Think of a class as a **recipe** and objects as the **dishes** cooked from it. The dishes go on the heap. One copy of the recipe goes in the Metaspace.

The metadata includes:

- the structure of the class (fields and methods)
- method bytecode
- constants
- annotations
- data used for optimization

```mermaid
flowchart LR
    subgraph N["Native memory"]
        M["Metaspace<br/>class metadata"]
    end
    subgraph H["Heap"]
        direction TB
        A["Objects"] ~~~ C["Class objects and<br/>static variables"] ~~~ S["Interned strings"]
    end
    S2["Stacks<br/>local variables"] --> H
    H -.-> M
```

#### PermGen and Metaspace

| | PermGen (before Java 8) | Metaspace (Java 8 and later) |
|---|---|---|
| Location | Next to the heap | Native memory |
| Class metadata | Yes | Yes |
| Interned strings and static variables | In PermGen | On the heap |
| Default size | Limited | No limit set |

The book says PermGen held interned strings until Java 8. In HotSpot they had already moved to the heap in Java 7.

### Class loading

A class is loaded when the program first needs it, for example when you create the first object of it. A **class loader** finds the class file and puts the metadata in the Metaspace. The next object of the same class **reuses** it.

```mermaid
flowchart TB
    A["new O()"] --> B{"Is O already loaded<br/>by this loader?"}
    B -->|No| C["Loader reads O.class"]
    C --> D["Metadata stored in Metaspace"]
    D --> E["Object created on the heap"]
    B -->|Yes| E
```

#### The built-in class loaders

```mermaid
flowchart TB
    B["Bootstrap loader<br/>core classes such as String"] --> P["Platform loader<br/>other JDK modules"]
    P --> A["Application loader<br/>your classes"]
    A --> D["Dynamic loaders<br/>plugins, app servers, frameworks"]
```

An arrow means "is the parent of". A loader usually asks its parent first.

```java
import java.util.ArrayList;

public class Loaders {
    public static void main(String[] args) {
        System.out.println("Loaders  -> " + Loaders.class.getClassLoader().getName());
        System.out.println("Driver   -> " + java.sql.Driver.class.getClassLoader().getName());
        System.out.println("String   -> " + String.class.getClassLoader());
        System.out.println("ArrayList-> " + ArrayList.class.getClassLoader());
    }
}
```

```text
Loaders  -> app
Driver   -> platform
String   -> null
ArrayList-> null
```

`null` stands for the bootstrap loader.

- Classes of the **built-in** loaders are never unloaded.
- **Dynamic** loaders, and their classes, can be garbage collected.

**Correction:** the book says the bootstrap loader loads the class loaders. Its job is wider: it loads the core Java classes. The book also leaves out the platform loader, added in Java 9.

### When is metadata released?

Metadata is freed only when its **class is unloaded**, and that happens only when its **class loader** is garbage collected. The loader can be collected only when nothing reachable refers to:

1. the loader itself,
2. any class it loaded (the `Class` object), and
3. any object of those classes.

**Correction:** the book mentions only the third condition.

### The book's example, step by step

One dynamic loader loads two classes, `O` and `P`. We create two `O` objects and one `P` object. In the figures, the dotted arrows show which metadata the loader owns.

#### Metaspace allocation

```mermaid
flowchart LR
    subgraph S["Stack"]
        direction LR
        r1["O ref 1"]
        r2["O ref 2"]
        r3["P ref"]
    end
    subgraph H["Heap"]
        direction TB
        subgraph ED["Young: Eden"]
            direction LR
            O1["O object 1"]
            O2["O object 2"]
            P1["P object"]
            CL["Class loader"]
        end
        subgraph SV["Young: Survivor"]
            direction LR
            SV0["empty"]:::empty
        end
        subgraph OLD["Old generation"]
            direction LR
            OLD0["empty"]:::empty
        end
        ED ~~~ SV ~~~ OLD
    end
    subgraph M["Metaspace (native memory)"]
        direction LR
        MO["Metadata O"]
        MP["Metadata P"]
    end
    r1 --> O1
    r2 --> O2
    r3 --> P1
    CL -.-> MO
    CL -.-> MP
    classDef o fill:#cfe2f3,stroke:#2f5d8a,color:#000
    classDef p fill:#ffe566,stroke:#8a7000,color:#000
    classDef cl fill:#4a86c8,stroke:#1d3f66,color:#fff
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    classDef empty fill:none,stroke-dasharray:5
    class O1,O2,MO o
    class P1,MP p
    class CL cl
```

The second `O` object adds **nothing** to the Metaspace.

#### Both O references out of scope

```mermaid
flowchart LR
    subgraph S["Stack"]
        direction LR
        r3["P ref"]
    end
    subgraph H["Heap"]
        direction TB
        subgraph ED["Young: Eden"]
            direction LR
            O1["O object 1"]
            O2["O object 2"]
            P1["P object"]
            CL["Class loader"]
        end
        subgraph SV["Young: Survivor"]
            direction LR
            SV0["empty"]:::empty
        end
        subgraph OLD["Old generation"]
            direction LR
            OLD0["empty"]:::empty
        end
        ED ~~~ SV ~~~ OLD
    end
    subgraph M["Metaspace (native memory)"]
        direction LR
        MO["Metadata O"]
        MP["Metadata P"]
    end
    r3 --> P1
    CL -.-> MO
    CL -.-> MP
    classDef o fill:#cfe2f3,stroke:#2f5d8a,color:#000
    classDef p fill:#ffe566,stroke:#8a7000,color:#000
    classDef cl fill:#4a86c8,stroke:#1d3f66,color:#fff
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    classDef empty fill:none,stroke-dasharray:5
    class MO o
    class P1,MP p
    class CL cl
    class O1,O2 dead
```

The `O` objects are garbage (red), but the GC has not run yet.

#### After garbage collection, run 1

```mermaid
flowchart LR
    subgraph S["Stack"]
        direction LR
        r3["P ref"]
    end
    subgraph H["Heap"]
        direction TB
        subgraph ED["Young: Eden"]
            direction LR
            ED0["empty"]:::empty
        end
        subgraph SV["Young: Survivor"]
            direction LR
            P1["P object"]
            CL["Class loader"]
        end
        subgraph OLD["Old generation"]
            direction LR
            OLD0["empty"]:::empty
        end
        ED ~~~ SV ~~~ OLD
    end
    subgraph M["Metaspace (native memory)"]
        direction LR
        MO["Metadata O"]
        MP["Metadata P"]
    end
    r3 --> P1
    CL -.-> MO
    CL -.-> MP
    classDef o fill:#cfe2f3,stroke:#2f5d8a,color:#000
    classDef p fill:#ffe566,stroke:#8a7000,color:#000
    classDef cl fill:#4a86c8,stroke:#1d3f66,color:#fff
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    classDef empty fill:none,stroke-dasharray:5
    class MO o
    class P1,MP p
    class CL cl
```

The `O` objects are gone. The `P` object and the loader survived and moved to a survivor space.

**Metadata O stays**, because its loader is still alive.

#### After garbage collection, run 2

```mermaid
flowchart LR
    subgraph S["Stack"]
        direction LR
        S0["empty"]:::empty
    end
    subgraph H["Heap"]
        direction TB
        subgraph ED["Young: Eden"]
            direction LR
            ED0["empty"]:::empty
        end
        subgraph SV["Young: Survivor"]
            direction LR
            SV0["empty"]:::empty
        end
        subgraph OLD["Old generation"]
            direction LR
            OLD0["empty"]:::empty
        end
        ED ~~~ SV ~~~ OLD
    end
    subgraph M["Metaspace (native memory)"]
        direction LR
        M0["empty"]:::empty
    end
    S ~~~ H ~~~ M
    classDef o fill:#cfe2f3,stroke:#2f5d8a,color:#000
    classDef p fill:#ffe566,stroke:#8a7000,color:#000
    classDef cl fill:#4a86c8,stroke:#1d3f66,color:#fff
    classDef dead fill:#f4a6a6,stroke:#a33,color:#000
    classDef empty fill:none,stroke-dasharray:5
```

The `P` reference is gone, so the `P` object, then the loader, then **both** sets of metadata can be freed. This assumes your code no longer holds the loader or its classes.

### Try it: watch a class being unloaded

Folder layout:

```text
demo/
├── Unload.java
└── plugins/
    ├── O.java
    └── P.java
```

`O` and `P` are empty classes (`public class O { }`). They are kept in `plugins` so that the application loader cannot see them.

```java
import java.lang.management.ManagementFactory;
import java.lang.ref.WeakReference;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Path;

public class Unload {
    static void report(String step, WeakReference<?> loader) {
        System.gc(); // a request, not a guarantee
        System.out.println(step + ": loader alive = " + (loader.get() != null)
                + ", classes unloaded = "
                + ManagementFactory.getClassLoadingMXBean().getUnloadedClassCount());
    }

    public static void main(String[] args) throws Exception {
        URL[] path = { Path.of("plugins").toUri().toURL() };
        URLClassLoader loader = new URLClassLoader(path);   // our dynamic loader
        WeakReference<ClassLoader> watch = new WeakReference<>(loader);

        Object o1 = loader.loadClass("O").getConstructor().newInstance();
        Object o2 = loader.loadClass("O").getConstructor().newInstance();
        Object p  = loader.loadClass("P").getConstructor().newInstance();
        System.out.println("same metadata for both O objects: " + (o1.getClass() == o2.getClass()));

        o1 = null;
        o2 = null;
        report("O references gone", watch);

        p = null;
        report("P reference gone ", watch);

        loader.close();
        loader = null;
        report("loader ref gone  ", watch);
    }
}
```

```bash
javac -d plugins plugins/*.java
javac Unload.java
java Unload
```

Output on OpenJDK 21:

```text
same metadata for both O objects: true
O references gone: loader alive = true, classes unloaded = 0
P reference gone : loader alive = true, classes unloaded = 0
loader ref gone  : loader alive = false, classes unloaded = 2
```

The third line matters: all objects are gone, but the variable `loader` still refers to the loader, so nothing is unloaded.

### When does the Metaspace trigger GC?

```mermaid
flowchart TB
    A["New class needs space"] --> B{"Above the<br/>high-water mark?"}
    B -->|No| C["Allocate"]
    B -->|Yes| D["Run GC to unload classes"]
    D --> E["Raise or lower the mark"]
    E --> F{"Enough space within<br/>MaxMetaspaceSize?"}
    F -->|Yes| C
    F -->|No| G["OutOfMemoryError: Metaspace"]
```

This is a simplified view. The order matters: the JVM tries GC **first** and throws the error only if that does not free enough. The book describes it the other way round.

#### The high-water mark

It is the level of Metaspace use that starts a GC. After the GC, the JVM adjusts it:

| Free space after GC | Effect | Why |
|---|---|---|
| Less than `MinMetaspaceFreeRatio` | Mark raised | Avoid another GC too soon |
| More than `MaxMetaspaceFreeRatio` | Mark lowered | Collect sooner next time |

### Metaspace flags

| Flag | Meaning | Default on my JDK 21 |
|---|---|---|
| `-XX:MetaspaceSize` | **First high-water mark**, not the starting size | about 21 MB |
| `-XX:MaxMetaspaceSize` | Upper limit | unlimited |
| `-XX:MinMetaspaceFreeRatio` | Raise the mark below this % free | 40 |
| `-XX:MaxMetaspaceFreeRatio` | Lower the mark above this % free | 70 |
| `-XX:CompressedClassSpaceSize` | Limit for the compressed class space, a part of the Metaspace | 1 GB |

Defaults can differ by platform. "Unlimited" still means limited by the memory of the machine, so consider setting a maximum in containers.

### Try it: a class loader leak

```java
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class Fill {
    public static void main(String[] args) throws Exception {
        boolean keep = args.length > 0 && args[0].equals("keep");
        URL[] path = { Path.of("plugins").toUri().toURL() };
        List<Class<?>> kept = new ArrayList<>();
        int count = 0;
        try {
            while (count < 50_000) {
                // a new loader means a new copy of O's metadata
                URLClassLoader loader = new URLClassLoader(path);
                Class<?> type = loader.loadClass("O");
                if (keep) {
                    kept.add(type); // keeps the class, so also its loader
                }
                loader.close();
                count++;
            }
            System.out.println("Loaded " + count + " times without error");
        } catch (OutOfMemoryError e) {
            kept.clear();
            System.out.println("OutOfMemoryError: " + e.getMessage() + " after " + count);
        }
    }
}
```

```bash
javac Fill.java
java -XX:MaxMetaspaceSize=32m Fill        # loaders are released
java -XX:MaxMetaspaceSize=32m Fill keep   # loaders are kept
```

```text
Loaded 50000 times without error
OutOfMemoryError: Metaspace after 5342
```

The only difference is whether the program keeps a reference. This is how repeated redeployment in an application server can fill the Metaspace.

Add `-Xlog:gc` to see the collections that the Metaspace triggers:

```text
Pause Young (Concurrent Start) (Metadata GC Threshold) 16M->13M(98M) 7.943ms
```

### Monitoring the Metaspace

From inside the program:

```java
import java.lang.management.ManagementFactory;
import java.lang.management.MemoryPoolMXBean;

public class Pools {
    public static void main(String[] args) {
        for (MemoryPoolMXBean pool : ManagementFactory.getMemoryPoolMXBeans()) {
            String name = pool.getName();
            if (name.contains("Metaspace") || name.contains("Class Space")) {
                System.out.println(name + ": " + pool.getUsage().getUsed() / 1024 + " KB used");
            }
        }
    }
}
```

```text
Metaspace: 592 KB used
Compressed Class Space: 65 KB used
```

From outside, replace `<pid>` with the process ID shown by `jps`:

```bash
jcmd <pid> VM.metaspace           # detailed Metaspace report
jcmd <pid> VM.classloader_stats   # memory per class loader
jstat -gc <pid> 1000              # MC = committed, MU = used (KB)
java -Xlog:class+unload Unload    # log each unloaded class
```

Since Java 16, the JVM also returns unused Metaspace memory to the operating system more promptly.

### Summary

- The **Metaspace** holds class metadata in native memory.
- Metadata is loaded **once per class per loader**.
- It is freed only when the **class loader** can be collected.
- Crossing the **high-water mark** triggers a GC.
- Metadata that keeps growing usually means a **class loader leak**.