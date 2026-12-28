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

These notes answer seven questions, in order:

1. What are the parts of Java memory?
2. Where do variables and objects live?
3. How is the heap organised?
4. How is memory freed?
5. Where does class information go?
6. How do you configure and monitor the JVM?
7. How do you find and avoid memory leaks?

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

`name` and `hobby` are references too. Each points to a separate `String` object. This is the picture after `setHobby("coding")`, before `same` is created:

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
    subgraph Metaspace
        C["Class: Person"]
        F["Fields: name, hobby"]
        M["Methods: setName(), setHobby()"]
    end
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

**Two things to keep in mind:**

- A string joined at runtime is an **ordinary heap object**, not a String Pool entry.
- In `println(joeBloggs.toString())`, `toString()` finishes **before** `println()` starts. The figure shows both frames only to list the methods used.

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

`"John"` is a literal, so it normally stays in the String Pool even though nothing in this code uses it now.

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

Lists are mutable too. `List.copyOf` takes a copy that cannot be modified.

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
%%{init: {"flowchart": {"rankSpacing": 6}}}%%
flowchart TB
    subgraph G[" "]
        direction LR
        R["GC root<br/>(local variable)"] --> A["Object A<br/>live"]
        A --> B["Object B<br/>live"]
        C["Object C<br/>garbage"] --> D["Object D<br/>garbage"]
        R ~~~ C
    end
    G ~~~ T["Figure:#nbsp;GC#nbsp;roots#nbsp;and#nbsp;live#nbsp;objects"]
    style G fill:none,stroke:none
    classDef live fill:#d5e8d4,stroke:#82b366,color:#000
    classDef dead fill:#f8cecc,stroke:#b85450,color:#000
    classDef caption fill:none,stroke:none
    class R,A,B live
    class C,D dead
    class T caption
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

```mermaid
flowchart TB
    H["<div style='display:flex;gap:40px;width:380px;text-align:center;white-space:nowrap'><div>Young generation<div style='box-sizing:border-box;width:170px;height:180px;line-height:178px;background:rgb(255,242,204);border:1px solid rgb(109,81,0);color:black'>Eden space</div><div style='box-sizing:border-box;width:170px;height:60px;line-height:58px;background:rgb(213,232,212);border:1px solid rgb(68,110,44);color:black'>Survivor space S0</div><div style='box-sizing:border-box;width:170px;height:60px;line-height:58px;background:rgb(213,232,212);border:1px solid rgb(68,110,44);color:black'>Survivor space S1</div></div><div>Old generation<div style='box-sizing:border-box;width:170px;height:300px;line-height:298px;background:rgb(238,238,238);border:1px solid rgb(54,57,61);color:black'>Tenured space</div></div></div><div style='text-align:center;margin-top:10px'>Figure: Heap generations</div>"]
    style H fill:none,stroke:none
```

| Space | Holds | Cleaned by |
|---|---|---|
| Eden | Newly created objects | Minor GC |
| S0 and S1 | Objects that survived at least one minor GC | Minor GC |
| Old generation | Long-lived objects | Major GC, when it fills |

- The two survivor spaces are the same size.
- One is always kept empty, ready to receive survivors.

#### The layout in G1

**G1**, the default collector, splits the heap into many small regions. Each region acts as eden, survivor or old. The three generations still exist, but not as solid blocks.

### The minor GC algorithm

A minor GC runs when eden has no room for a new object:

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

**Why copy?** Only live objects are copied. Clearing the rest costs almost nothing, and the survivors end up packed together with no gaps.

**Early promotion:** if the target survivor space fills up, objects move to the old generation before reaching the threshold age.

### Minor GC with S0 as the target

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 80, "rankSpacing": 1}}}%%
flowchart TB
    subgraph G[" "]
        direction LR
        E["#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;Eden#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;"] -->|"live, age = 1"| S0["#nbsp;#nbsp;#nbsp;S0 (target)#nbsp;#nbsp;#nbsp;"]
        S1["#nbsp;#nbsp;S1 (source)#nbsp;#nbsp;"] -->|"young survivors, age + 1"| S0
        S1 -->|"old enough"| O["Old generation"]
    end
    G ~~~ C["Figure:#nbsp;Minor#nbsp;GC#nbsp;with#nbsp;S0#nbsp;as#nbsp;the#nbsp;target"]
    style G fill:none,stroke:none
    style E fill:#fff2cc,stroke:#000,color:#000
    style S0 fill:#d5e8d4,stroke:#000,color:#000
    style S1 fill:#d5e8d4,stroke:#000,color:#000
    style O fill:#eeeeee,stroke:#36393d,color:#000
    style C fill:none,stroke:none
    linkStyle default interpolate linear
```

### Minor GC with S1 as the target

The next run swaps the roles.

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 80, "rankSpacing": 1}}}%%
flowchart TB
    subgraph G[" "]
        direction LR
        E["#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;Eden#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;#nbsp;"] -->|"live, age = 1"| S1["#nbsp;#nbsp;#nbsp;S1 (target)#nbsp;#nbsp;#nbsp;"]
        S0["#nbsp;#nbsp;S0 (source)#nbsp;#nbsp;"] -->|"young survivors, age + 1"| S1
        S0 -->|"old enough"| O["Old generation"]
    end
    G ~~~ C["Figure:#nbsp;Minor#nbsp;GC#nbsp;with#nbsp;S1#nbsp;as#nbsp;the#nbsp;target"]
    style G fill:none,stroke:none
    style E fill:#fff2cc,stroke:#000,color:#000
    style S0 fill:#d5e8d4,stroke:#000,color:#000
    style S1 fill:#d5e8d4,stroke:#000,color:#000
    style O fill:#eeeeee,stroke:#36393d,color:#000
    style C fill:none,stroke:none
    linkStyle default interpolate linear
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

Some lines of the output (timestamps removed; your numbers will differ):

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
| `-XX:MaxTenuringThreshold` | Age at which objects are promoted, 0 to 16 (16 means never by age) | 15 |
| `-XX:PretenureSizeThreshold` | Larger objects go straight to old (serial collector, not G1) | 0 (off) |

A common starting point is a young generation of 25% to 33% of the heap. Measure your own application before changing it.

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

Output:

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

#### Step one, direct references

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

Starting again from the "After sweeping" picture, we need 4 units for object H.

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

**G1 is the default.** From JDK 27 it is chosen in all environments. Earlier versions could choose Serial on small machines.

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

G1 is the **default garbage collector** since Java 9 on server-class machines.

**The problem:** cleaning a large heap all at once takes a long time, and your application has to wait.

**G1's answer:** split the heap into many small blocks, and clean only **some of them** each time.

**Regions**

The blocks are called **regions**. They all have the same size (usually 1 MB to 32 MB), and each one has one job at a time. Here is a small example of a G1 heap:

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

The regions of one type **do not need to be next to each other**. They can be anywhere in the heap.

| Color | Region type | What it holds |
|---|---|---|
| Yellow | **Eden** | New objects |
| Yellow | **Survivor** | Young objects that survived at least one collection |
| Blue | **Old** | Objects that have lived for a long time |
| Purple | **Humongous** | Very large objects (half a region or bigger) |
| Dashed | **Free** | Nothing yet |

A region's job can change. For example, after an Eden region is cleaned, it becomes Free, and later it can be used as Old.

In G1, a **humongous object** is an object that is at least half the size of a region, such as a very large array.

**Why G1 treats it separately?**

**It may not fit.** A very large object can be bigger than a whole region, so G1 gives it several free regions next to each other.

**Copying it is expensive.** G1 normally moves live objects from region to region. A humongous object is not created in Eden and is normally not copied. It goes straight into its own regions, which count as part of the old generation.

**Why "Garbage First"?**

Imagine three old regions:

| Region | Garbage | Live objects |
|---|---|---|
| A | 90% | 10% |
| B | 50% | 50% |
| C | 10% | 90% |

G1 cleans **A first**. It frees the most memory and has the least to copy.

**How G1 works**

G1 cleans **a few regions at a time**, so it does not have to stop your application for the whole heap.

```mermaid
flowchart LR
    E["1. New objects<br/>go into Eden"] --> Y["2. Young collection<br/>app stops"]
    Y -->|old space filling| M["3. Concurrent marking<br/>app mostly runs"]
    M --> X["4. Mixed collections<br/>app stops"]
    Y -->|Eden fills again| E
    X --> E
    classDef run fill:#b7e1a1,stroke:#4a7a32,color:#000
    classDef stop fill:#f4a6a6,stroke:#a33,color:#000
    class E,M run
    class Y,X stop
```

**1. New objects go into Eden**

Your program creates objects in Eden regions. Humongous objects are the exception and get their own regions.

**2. Young collection (app stops)**

When Eden's share of the heap is full, G1 pauses the application and:

- finds the young objects that are still in use
- copies them into Survivor regions, or into Old regions if they have survived long enough
- marks the emptied regions as Free

Dead objects are never copied, so this is fast when most objects die young.

**Example:** A and D are still in use. B and C are garbage.

```mermaid
flowchart LR
    subgraph before["Before"]
        direction TB
        r1["R1: Eden<br/>A, B"] ~~~ r2["R2: Eden<br/>C, D"] ~~~ r3["R3: Free"]
    end
    subgraph after["After"]
        direction TB
        s1["R1: Free"] ~~~ s2["R2: Free"] ~~~ s3["R3: Survivor<br/>A, D"]
    end
    before ==>|copy live objects| after
    classDef young fill:#ffe0a3,stroke:#8a6000,color:#000
    classDef free fill:none,stroke-dasharray:5
    class r1,r2,s3 young
    class r3,s1,s2 free
```

**3. Concurrent marking (app mostly runs)**

Old objects slowly fill the heap. At about 45% full (G1 later adjusts this), G1 starts checking which old objects are still in use. Most of this work runs alongside your application, with a few short pauses. Regions with **no live objects** are freed right away.

**4. Mixed collections (app stops)**

G1 now knows how much garbage each old region has. It cleans all the young regions plus **some** old regions, choosing those with the most garbage first. It spreads this work over several short pauses.

**How G1 controls pause time**

You give G1 a goal (200 ms by default). It estimates how long each region takes to clean, and picks only as many as it expects to fit. This is a target, not a guarantee.

**When things go wrong**

If new objects arrive faster than G1 can free space, it runs a **full GC** over the whole heap. This causes a long pause.

**Useful flags**

| Flag | Meaning |
|---|---|
| `-XX:MaxGCPauseMillis=200` | Target pause time (default 200 ms). It is a goal, not a promise. |
| `-XX:G1HeapRegionSize=8m` | Size of each region |
| `-XX:InitiatingHeapOccupancyPercent=45` | How full the heap is when marking first starts |
| `-XX:+UseStringDeduplication` | Equal strings share the same character data |

A smaller pause target means G1 cleans less each time, so it has to clean more often.

**In one line:** G1 keeps pauses short by cleaning the heap a few regions at a time, starting with the ones that have the most garbage.

#### ZGC (Z Garbage Collector)

ZGC does marking **and moving** while the application runs. Its pauses are typically **under 1 ms** and do not grow with the heap size.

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

#### Shenandoah

Another low-pause collector that also moves objects while the application runs. It is enabled with `-XX:+UseShenandoahGC`, although some JDK builds do not include it.

#### CMS (removed)

You may still see **Concurrent Mark Sweep** in older material. It cleaned the old generation mostly while the application ran, but did not compact, so memory became fragmented. It was **removed in Java 14**. Use G1 or ZGC instead.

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

Change the flag to compare. On JDK 21, add `-XX:+ZGenerational` for ZGC. One line from each collector (your numbers will differ):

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
- **G1** is the default; **ZGC** is for very short pauses.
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
| Interned strings and static variables | In PermGen until Java 6, on the heap in Java 7 | On the heap |
| Default size | Limited | No limit set |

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

### When is metadata released?

Metadata is freed only when its **class is unloaded**, and that happens only when its **class loader** is garbage collected. The loader can be collected only when nothing reachable refers to:

1. the loader itself,
2. any class it loaded (the `Class` object), and
3. any object of those classes.

### Example, step by step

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

Output:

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

This is a simplified view. The order matters: the JVM tries GC **first** and throws the error only if that does not free enough.

#### The high-water mark

It is the level of Metaspace use that starts a GC. After the GC, the JVM adjusts it:

| Free space after GC | Effect | Why |
|---|---|---|
| Less than `MinMetaspaceFreeRatio` | Mark raised | Avoid another GC too soon |
| More than `MaxMetaspaceFreeRatio` | Mark lowered | Collect sooner next time |

### Metaspace flags

| Flag | Meaning | Default on JDK 21 |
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

## Configuring and Monitoring the JVM

**Tuning** means changing JVM settings to make an application run better. It is done in small, measured steps.

### Tune last

Fix these first, in this order:

```mermaid
flowchart LR
    A["1. Fix the code"] --> B["2. Check the hardware"] --> C["3. Tune the JVM"]
```

No JVM setting can rescue this loop, because `i` never changes:

```java
List<Integer> list = new ArrayList<>();
int i = 0;
while (i < 100) {
    list.add((int) Math.ceil(Math.random() * 1000));   // i++ is missing
}
```

### The tuning loop

Change **one thing at a time**, so you know what made the difference.

```mermaid
flowchart TB
    A["Measure"] --> B["Change one setting"]
    B --> C["Measure again"]
    C --> D{"Better?"}
    D -->|Yes| E["Keep it"]
    D -->|No| F["Undo it"]
    E --> A
    F --> A
```

### What to measure

| Metric | Question it answers | Example |
|---|---|---|
| **Memory use** | How much does the application need when it is healthy? | 300 MB after GC |
| **Latency** | How long does one request take? | 40 ms per HTTP request |
| **Throughput** | How much work is done in a given time? | 2,000 requests per second |

- Leave free room above the normal memory use, but not so much that other programs on the machine suffer.
- A slow response is not always a memory problem. Check the network and other services too.
- Higher throughput often needs more memory, and can make pauses longer.

### The tools

| Tool | Use it to | Comes with the JDK |
|---|---|---|
| `jps` | List Java processes and their IDs | Yes |
| `jstat` | Watch GC numbers over time | Yes |
| `jcmd` | Ask a running JVM for reports and heap dumps | Yes |
| `jhsdb` | Attach to a process or a crash dump | Yes |
| **VisualVM** | See graphs of CPU, heap, classes and threads | No, [download it](https://visualvm.github.io/) |

### A program to watch

```java
import java.util.ArrayList;
import java.util.List;

public class ExampleAnalysis {
    static List<String> stringList = new ArrayList<>();

    public static void main(String[] args) throws InterruptedException {
        for (int i = 0; i < 3_000_000; i++) {
            stringList.add("String " + i);      // kept, so the old generation grows
            if (i % 50_000 == 0) {
                Thread.sleep(200);              // slow it down so we can watch
            }
        }
        System.out.println("done: " + stringList.size());
    }
}
```

Compile and run it, then find its process ID from a second terminal:

```bash
javac ExampleAnalysis.java
java -Xms64m -Xmx512m ExampleAnalysis
jps -l
```

```text
22077 ExampleAnalysis
```

### jstat: numbers over time

```bash
jstat -gcutil 22077 1000 3     # every 1000 ms, 3 times
```

```text
  S0     S1     E      O      M     CCS    YGC     YGCT     FGC    FGCT     CGC    CGCT       GCT
     - 100.00  37.50  61.83  48.06   7.46     15     0.130     0     0.000     8     0.003     0.133
     - 100.00  52.94  76.88  48.06   7.46     16     0.145     0     0.000     8     0.003     0.148
     - 100.00  50.00  83.54  48.06   7.46     17     0.162     0     0.000     8     0.003     0.165
```

Here the old generation (`O`) keeps rising, because the program keeps every string.

| Column | Meaning |
|---|---|
| `S0`, `S1` | Survivor spaces, % used |
| `E`, `O` | Eden and old generation, % used |
| `M`, `CCS` | Metaspace and compressed class space, % used |
| `YGC`, `YGCT` | Number of young collections, and their total time in seconds |
| `FGC`, `FGCT` | Number of full collections, and their total time |
| `CGC`, `CGCT` | Number of concurrent collections, and their total time |
| `GCT` | Total GC time |

`jstat -gc` shows the same spaces in KB: names ending in `C` are **capacity** (`EC`) and in `U` are **used** (`EU`). Add `-t` for a timestamp.

### jcmd and jhsdb: what is in the heap

```bash
jcmd 22077 GC.class_histogram          # which classes use the most memory
jcmd 22077 GC.heap_info                # heap sizes right now
jcmd 22077 GC.heap_dump /tmp/app.hprof # save the whole heap to a file
jhsdb jmap --heap --pid 22077          # heap configuration and usage
```

```text
 num     #instances         #bytes  class name (module)
   1:       2358076       75553120  [B (java.base)
   2:       2357996       56591904  java.lang.String (java.base)
```

`[B` means `byte[]`, which holds the characters of each string.

Attaching with `jhsdb` pauses the application and may need extra permissions, so take care on a production server.

### VisualVM: the same data as graphs

Start VisualVM, then choose your process in the **Applications** list.

| Tab | Shows |
|---|---|
| **Overview** | Java version and JVM arguments |
| **Monitor** | Graphs of CPU, GC activity, heap, classes and threads |
| **Threads** | What each thread is doing over time |
| **Sampler** | Takes snapshots at intervals; light on the application |
| **Profiler** | Adds measuring code; detailed, but slows the application |

Use the Profiler on a development machine, not in production.

### Heap size and thread stack size

See the defaults on your machine:

```bash
java -XX:+PrintFlagsFinal -version | grep HeapSize      # macOS and Linux
java -XX:+PrintFlagsFinal -version | findstr HeapSize   # Windows
```

| Flag | Meaning | Example |
|---|---|---|
| `-Xms` | Initial heap size | `-Xms1g` |
| `-Xmx` | Maximum heap size | `-Xmx2g` |
| `-Xss` | Stack size of **each** thread (often 1 MB by default) | `-Xss1m` |
| `-Xmn` | Young generation size | `-Xmn512m` |
| `-XX:MaxRAMPercentage` | Maximum heap as a share of memory (default 25); useful in containers | `-XX:MaxRAMPercentage=50` |

```bash
java -Xms1g -Xmx2g -Xss1m ExampleAnalysis
```

A common rule is to give the heap no more than half of the machine's memory. The JVM also needs memory for the Metaspace, stacks and native code.

| Heap size | Collections | Risk |
|---|---|---|
| Too small | Very frequent | High CPU use, `OutOfMemoryError` |
| Too large | Less frequent | Wasted memory, and longer pauses with some collectors |

As a rough target, spend **less than 5%** of the running time in GC.

### Save a heap dump on failure

A **heap dump** is a snapshot of all objects in memory.

```bash
java -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/tmp/dumps ExampleAnalysis
```

A heap dump can contain passwords and personal data, so store it safely.

### Metaspace settings

See the Metaspace chapter for how these work.

```bash
java -XX:MetaspaceSize=128m -XX:MaxMetaspaceSize=256m ExampleAnalysis
```

### Choosing a collector

```bash
java -XX:+UseSerialGC   ExampleAnalysis
java -XX:+UseParallelGC -XX:ParallelGCThreads=4 ExampleAnalysis
java -XX:+UseG1GC       ExampleAnalysis
java -XX:+UseZGC        ExampleAnalysis
```

`+` turns an option **on** and `-` turns it **off**.

`System.gc()` only **suggests** a collection. Do not rely on it.

### Reading the heap graph

A healthy heap looks like the teeth of a **saw**: it rises as objects are created and falls back to about the same level after each GC. If the low points keep climbing, suspect a **memory leak**.

### Key points

- Improve code before tuning.
- Measure memory, latency and throughput.
- Change one setting at a time.
- Turn on heap dumps before you need them.

## Avoiding Memory Leaks

### What is a memory leak?

A **memory leak** is memory held by objects that the program **no longer needs**. The garbage collector cannot remove them, because they are still **reachable**.

Think of a cupboard where you keep adding boxes and never throw any out. One day nothing more fits.

The effects:

- the application gets slower as GC works harder
- it needs restarting now and then
- it eventually fails with `OutOfMemoryError`

A bigger server only delays the failure, and costs more. Code that runs often leaks faster.

### A leaking program

```java
import java.util.ArrayList;
import java.util.List;

public class Leak {
    record Person(String name) { }

    public static void main(String[] args) {
        List<Person> list = new ArrayList<>();
        while (true) {
            Person p = new Person("John");
            list.add(p);                 // the list keeps every Person alive
        }
    }
}
```

`p` is replaced on every pass, but the **list** still refers to every `Person`.

```mermaid
flowchart LR
    S["Stack<br/>list"] --> L["ArrayList"]
    L --> A["Person"]
    L --> B["Person"]
    L --> C["Person"]
    L --> D["... millions more"]
```

### Spotting a leak

```mermaid
flowchart TB
    A["1. Watch heap use"] -->|keeps climbing| B["2. Watch GC activity"]
    B -->|busy but frees little| C["3. Take a heap dump"]
    C --> D["4. Find the biggest class"]
    D --> E["5. Find what refers to it"]
```

This program prints the heap still used **after** each GC. Run it in `leak` mode or `fixed` mode.

```java
import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.List;

public class Watch {
    public static void main(String[] args) {
        boolean leak = args[0].equals("leak");
        List<byte[]> list = new ArrayList<>();
        var memory = ManagementFactory.getMemoryMXBean();
        for (int step = 1; step <= 10; step++) {
            for (int i = 0; i < 5_000; i++) {
                list.add(new byte[1024]);
            }
            if (!leak) {
                list.clear();
            }
            System.gc();
            System.out.println("step " + step + ": "
                    + memory.getHeapMemoryUsage().getUsed() / (1024 * 1024) + " MB used after GC");
        }
    }
}
```

```bash
javac Watch.java
java -Xmx128m Watch leak
java -Xmx128m Watch fixed
```

With a leak, the used memory only goes up:

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#c0392b"}}}}%%
xychart-beta
    title "Leak"
    x-axis "Step" [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    y-axis "MB used after GC" 0 --> 60
    line [6, 11, 16, 21, 26, 31, 36, 41, 46, 51]
```

Without one, it stays flat:

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2e7d32"}}}}%%
xychart-beta
    title "Fixed"
    x-axis "Step" [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    y-axis "MB used after GC" 0 --> 60
    line [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
```

### Finding the cause with a heap dump

```bash
javac Leak.java
java -Xmx64m -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=leak.hprof Leak
```

```text
java.lang.OutOfMemoryError: Java heap space
Dumping heap to leak.hprof ...
```

Open `leak.hprof` in VisualVM (**File, Load**) or in Eclipse Memory Analyzer:

1. In the class list, `Leak$Person` has a huge number of instances.
2. Pick one instance and look at its **references**.
3. You will see that an `ArrayList` holds it. That is the leak.

![Leak.java](image/leak.person.png)

### Fixing it

Drop the old list when you have finished with it:

```java
import java.util.ArrayList;
import java.util.List;

public class Fixed {
    record Person(String name) { }

    public static void main(String[] args) {
        List<Person> list = new ArrayList<>();
        for (int i = 1; i <= 50_000_000; i++) {
            list.add(new Person("John"));
            if (i % 1_000 == 0) {
                list = new ArrayList<>();   // old list and its Persons become garbage
            }
        }
        System.out.println("finished, no OutOfMemoryError");
    }
}
```

```text
finished, no OutOfMemoryError
```

Replacing the list makes the old list, and the 1,000 objects in it, eligible for GC.

### Common pitfalls

#### Setting references to null

```java
Person person = new Person();
// ... use it ...
person = null;                 // the object is now eligible, if nothing else refers to it
```

This is **rarely needed**: a local variable disappears when its method returns. It helps mainly with **long-lived** fields, arrays or collections.

#### Not closing resources

Files, sockets and database connections hold memory and operating system resources until they are **closed**. Unclosed writers can also lose data that is still in a buffer.

Use **try-with-resources**. It closes everything automatically, even when an exception is thrown.

```java
try (BufferedReader reader = new BufferedReader(new FileReader("data.txt"))) {
    System.out.println(reader.readLine());
} catch (IOException e) {
    e.printStackTrace();
}
```

This runnable example shows the closing order, which is the reverse of opening:

```java
public class Resources {
    static class Demo implements AutoCloseable {
        private final String name;
        Demo(String name) { this.name = name; System.out.println("open  " + name); }
        @Override public void close() { System.out.println("close " + name); }
    }

    public static void main(String[] args) {
        try (Demo file = new Demo("file"); Demo reader = new Demo("reader")) {
            throw new IllegalStateException("read failed");
        } catch (IllegalStateException e) {
            System.out.println("caught: " + e.getMessage());
        }
    }
}
```

```text
open  file
open  reader
close reader
close file
caught: read failed
```

#### Static collections

A `static` collection lives as long as its class, which is usually as long as the application.

```java
class Registry {
    private static final List<Person> people = new ArrayList<>();

    static void add(Person p) {
        people.add(p);        // never removed, so never collected
    }
}
```

Fix it by removing entries, limiting the size, or storing the data in a database or a cache that expires old entries.

#### WeakHashMap

A `WeakHashMap` holds its **keys** weakly. When nothing else uses a key, the entry can be removed.

```java
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;

public class Weak {
    public static void main(String[] args) throws InterruptedException {
        Map<Object, String> strong = new HashMap<>();
        Map<Object, String> weak = new WeakHashMap<>();
        strong.put(new Object(), "value");   // nobody else keeps these keys
        weak.put(new Object(), "value");

        for (int i = 0; i < 50 && !weak.isEmpty(); i++) {
            System.gc();
            Thread.sleep(20);
        }
        System.out.println("HashMap size:     " + strong.size());
        System.out.println("WeakHashMap size: " + weak.size());
    }
}
```

```text
HashMap size:     1
WeakHashMap size: 0
```

Use it only when it is fine to lose the entry. The **values** are held strongly, so a value that refers to its own key keeps the entry alive.

#### Other frequent causes

| Cause | Fix |
|---|---|
| Listeners or callbacks added and never removed | Remove them when done |
| A cache with no size limit | Set a limit or expiry time |
| `ThreadLocal` values in a thread pool | Call `remove()` after use |
| A long-lived inner class object holding its outer object | Make the nested class `static` |
| Keys without proper `equals()` and `hashCode()` | Implement both, or use a `record` |

### Using less memory

These are not leaks, but they create work for the GC.

```java
import com.sun.management.ThreadMXBean;
import java.lang.management.ManagementFactory;

public class Allocation {
    static final ThreadMXBean BEAN = (ThreadMXBean) ManagementFactory.getThreadMXBean();
    static Object sink;

    static void measure(String label, Runnable work) {
        long before = BEAN.getCurrentThreadAllocatedBytes();
        work.run();
        long kb = (BEAN.getCurrentThreadAllocatedBytes() - before) / 1024;
        System.out.println(label + kb + " KB");
    }

    public static void main(String[] args) {
        measure("String +=      : ", () -> {
            String s = "";
            for (int i = 0; i < 10_000; i++) s += i;
            sink = s;
        });
        measure("StringBuilder  : ", () -> {
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 10_000; i++) sb.append(i);
            sink = sb.toString();
        });
        measure("Long total     : ", () -> {
            Long total = 0L;
            for (long i = 0; i < 1_000_000; i++) total += i;   // new Long again and again
            sink = total;
        });
        measure("long total     : ", () -> {
            long total = 0;
            for (long i = 0; i < 1_000_000; i++) total += i;
            sink = total;
        });
    }
}
```

Memory allocated:

```text
String +=      : 185677 KB
StringBuilder  : 182 KB
Long total     : 23437 KB
long total     : 0 KB
```

- **Strings are immutable**, so `+=` in a loop builds a new string each time. Use `StringBuilder`.
- **Wrappers** such as `Long` are objects. Arithmetic on them can create a new object each time, so prefer primitives. (Small values are cached and reused.)
- `BigInteger` and `BigDecimal` cost more than `long` and `double`. Still use `BigDecimal` where exact decimals matter, such as money.

### Key points

- A leak is an unwanted object that is still reachable.
- Rising memory after GC is the warning sign.
- A heap dump shows **what** is piling up and **who** holds it.
- Close resources with try-with-resources.
- Watch static collections, caches and listeners.