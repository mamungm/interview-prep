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

## Different Parts of the Java Memory

### Why it matters

Poor memory use slows applications down or crashes them. You control it in two ways: writing memory-aware code, and configuring the JVM.

### Computer memory vs. storage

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

The JVM runs **bytecode**, not Java source. That is why the same program runs on any platform with a JVM, and why Kotlin and Scala can use it too.

In C and C++ you free memory yourself (`malloc` / `free`), which risks dangling pointers and memory leaks. In Java, the **garbage collector** frees unused objects for you.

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

| Area | What it holds |
|---|---|
| **Stack** | Method frames: local primitives and references |
| **Heap** | All objects |
| **Metaspace** | Class information: bytecode, constant pool, annotations |
| **Runtime constant pool** | A class's constants and symbolic names (part of the method area) |
| **PC register** | Address of the instruction the thread is running |
| **Native method stack** | Frames for non-Java code, such as C |

> **Metaspace** replaced **PermGen** in Java 8.

#### Stack

Each method call **pushes** a frame. When the method ends, the frame is **popped**. Only the top (current) frame is active.

```mermaid
flowchart TB
    C["calculate() : current frame (top)"] --> B["process()"] --> A["main() (bottom)"]
```

A frame has three parts:

```mermaid
flowchart LR
    F["Stack frame"] --> L["Local variable array<br/>this, parameters, locals"]
    F --> O["Operand stack<br/>workspace for calculations"]
    F --> D["Frame data<br/>constant pool link, return, exceptions"]
```

For `x + y`: push `x`, push `y`, pop both, add, push the result.

In instance methods, slot 0 of the local variable array is `this`. Static methods have no `this`.

#### Heap

```java
public static void main(String[] args) {
    int x = 5;
    Person p = new Person();
    p.setName("maaike");
    p.setHobby("coding");
}
```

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

#### Metaspace

- **What it stores:** runtime information about each loaded class, including method code, constructor code and the constant pool.
- **Shared:** all threads use the same method area.
- **Specification vs. implementation:** the JVM specification defines the method area, and HotSpot implements it as Metaspace.
- **History:** Metaspace replaced PermGen in Java 8.
- **Memory:** Metaspace uses native memory and can grow as needed, up to any limit you set with -XX:MaxMetaspaceSize.

```mermaid
flowchart LR
    subgraph Metaspace
        C["Class: Person"]
        F["Fields: name, hobby"]
        M["Methods: setName(), setHobby()"]
    end
```

#### PC register

- **Purpose:** holds the address of the JVM instruction the thread is currently executing.
- **One per thread:** each thread has its own PC register.
- **Thread switching:** lets a thread resume exactly where it stopped.
- **Native methods:** its value is undefined while a thread runs native code.
- **Not the call stack:** the PC register tracks the current instruction, while the JVM stack holds the method frames.

#### Native Method Stack

- **Also known as:** C stack.
- **Purpose:** supports native methods, which are written outside Java (for example, in C).
- **Similar to the JVM stack:** it holds the data for native code, as the JVM stack does for Java code.
- **One per thread:** each thread gets its own.
- **JVM-dependent:** implementation varies, and a JVM without native method support does not need one.

### Variables

- **Primitives (8):** `byte`, `short`, `int`, `long`, `float`, `double`, `char`, `boolean`. The variable holds the value itself.
- **References:** class, array, interface or `null`. The variable holds the location of an object.
- **Wrappers** (`Integer`, `Boolean`, ...) are objects, so they live on the heap.

A primitive declared **inside a method** is on the stack. A primitive that is a **field of an object** is on the heap, inside that object (explained in Chapter 2).

### Storing Variables on the Stack

- **Use:** the stack holds method variables (primitives and references) during execution.
- **One per thread:** each thread has its own stack, made of frames.
- **Method call:** a new frame is added, and removed when the method finishes.
- **Current method and frame:** the method the thread is executing now, and the frame holding its data.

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

### Current Frame and Current Method

- **LIFO order:** like a stack of plates, only the top frame is accessible.
- **Current frame:** the top frame, which belongs to the current method (the one executing).
- **Method call:** a new frame is pushed on top and becomes the current frame.
- **Method return:** the frame is removed, and control goes back to the caller's frame.
- **One per thread:** every thread has its own current frame.

| Thread | Current method |
|---|---|
| Thread 1 | `y` |
| Thread 2 | `c` |
| Thread 3 | `k` |

### Elements of the Frame

A stack frame holds everything a method needs while it runs.

- **Local variable array:** stores the method's parameters and local variables, accessed by index.
- **Operand stack:** a working area where values are pushed, popped and calculated.
- **Frame data:** holds the constant pool reference and the information for returning and handling exceptions.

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

#### The Array of Local Variables

- **Stores:** the method's parameters and local variables, accessed by index.
- **Size:** fixed at compile time.
- **One slot:** `byte`, `short`, `int`, `char`, `float`, `boolean` and references.
- **Two slots:** `long` and `double` (64-bit).
- **Instance method:** index 0 holds `this`, and parameters start at index 1.
- **Static method:** there is no `this`, so parameters start at index 0.

#### The Operand Stack

- **Purpose:** a working area for calculations, empty when the frame is created.
- **Example, `x + y`:** push `x`, push `y`, pop both, add, then push the result.
- **Method calls:** also used to pass parameters and receive return values.

#### Frame Data

- **Constant pool reference:** points to the runtime constant pool of the current method's class.
- **Method completion:** supports normal return and exception handling.
- **Dynamic linking:** symbolic names in the constant pool are resolved to actual classes, methods and fields at runtime.

#### Values on the Stack

- **Primitive locals:** the value is stored directly in the frame.
- **Objects:** stored on the heap, with only the reference in the frame.
- **Wrapper classes:** `Integer`, `Boolean` and others are objects, unlike `int` and `boolean`.
- **After the method ends:** its frame and local values are removed.

#### Primitives and Wrapper Classes

- **Primitives:** start with a lowercase letter and hold the value itself.
- **Wrappers:** are classes that start with a capital letter, so their instances are objects on the heap.
- **Names:** most differ only in the first letter, but `int` and `char` become `Integer` and `Character`.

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

#### Creating Objects in Java

- **Object:** a bundle of values, created from a class.
- **`new` keyword:** creates the object on the heap.

~~~java
Person p = new Person();
~~~

Here, `p` is a reference to the new `Person` object. As a local variable, `p` is on the stack.

#### Storing Objects on the Heap

- **Holds:** all objects in the application.
- **Access:** only through a reference, which has a type.
- **Sharing:** any code or thread that has the reference can access the object.
- **Object contents:** primitive fields are stored directly, while object fields hold references.
- **Error:** `OutOfMemoryError` is thrown when the heap has no room for a new object.

```java
public static void main(String[] args) {
    int x = 5;
    Person p = new Person();
    p.setName("maaike");
    p.setHobby("coding");
}
```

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

*Figure : Connection between the stack and the heap*

#### Exploring the Metaspace

- **Holds:** the class metadata needed at runtime.
- **Specification:** it is HotSpot's implementation of the method area.
- **History:** replaced PermGen in Java 8.
- **Metadata includes:** the internal class structure (`Klass`), method bytecode, the constant pool and annotations.

#### Chapter Summary

- **Computer memory:** programs run in main memory (mainly RAM), not in storage.
- **JVM components:** class loader, runtime data areas and execution engine.
- **Runtime data areas:** heap, stack, method area, PC register and native method stack.
- **Stack:** method frames, private to each thread.
- **Heap:** objects, shared across the application.
- **Metaspace:** class metadata.

## Primitives and Objects in Java Memory

- **Primitives:** local variables and parameters are on the stack; instance fields are on the heap, inside their object.
- **Objects:** live on the heap.
- **References:** on the stack if local, inside the object if they are fields.

#### Object instantiation errors

```java
interface Walkable {}
abstract class Human {}
class Person extends Human implements Walkable {}

Human h = new Human();       // compile error
Walkable w = new Walkable(); // compile error
```

Abstract classes and interfaces can be reference types, but you cannot create objects from them.

#### The errors fixed

```java
Human h = new Person();
System.out.println(h.toString());

Walkable w = new Person();
System.out.println(w.toString());
```

`new` needs a concrete class. It creates the object on the heap and returns a reference to it.

#### Stack and heap code

```java
class Person extends Human implements Walkable {
    private String name;
    private int age;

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

`x` is a local primitive, `joeBloggs` is a local reference, and `name` and `age` are fields.

#### Stack and heap

```mermaid
flowchart LR
    subgraph S["Stack"]
        T["toString() frame (top)<br/>decoratedName"]
        P["println() frame"]
        M["main() frame (bottom)<br/>args, x = 0, joeBloggs"]
    end
    subgraph H["Heap"]
        O["Person object<br/>name, age = 23"]
        A["String[] object<br/>length 0"]
        R["My name is Joe Bloggs and<br/>I am 23 years old."]
        subgraph SP["String Pool"]
            J["Joe Bloggs"]
            L1["My name is"]
            L2["and I am"]
            L3["years old."]
        end
    end
    M -->|joeBloggs| O
    M -.->|args| A
    O -->|name| J
    T -->|decoratedName| R
```

Frames stack up as `main()` calls `println()`, with `toString()` on top. String literals are in the String Pool.

**Correction:** the book draws the joined result inside the String Pool. A string built at runtime is an ordinary heap object, so it is shown outside the pool here.

#### Call-by-value code

```java
// Person has name, age, getters and setters
public static void main(String[] args) {
    int age = 20;
    Person john = new Person("John", age);
    change(john, age);
    System.out.println(john.getName() + " " + age); // Michael 20
}

public static void change(Person adult, int age) {
    age = 90;
    adult.setName("Michael");
}
```

Java always passes a **copy**: a copy of the value for a primitive, and a copy of the reference for an object.

#### Initial state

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

Before `change()` is called, `main()` holds `age` and a reference to the `Person`.

#### Entering change()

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

The new frame gets copies. `john` and `adult` refer to the **same object**.

#### Exiting change()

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

Only the copy of `age` changes to 90. The shared object's `name` now refers to `Michael`.

#### After change() returns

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

The `change()` frame is gone. `age` is still 20, but the name change remains.

**Correction:** the book says `"John"` can now be garbage collected. As a literal, it normally stays in the pool while its class remains loaded.

#### Code with escaping references

```java
class Person {
    private StringBuilder name;
    Person(StringBuilder name) { this.name = name; }
    public StringBuilder getName() { return name; }
}

StringBuilder sb = new StringBuilder("Dan");
Person p = new Person(sb);
sb.append("Dan");
System.out.println(p.getName()); // DanDan

StringBuilder sb2 = p.getName();
sb2.append("Dan");
System.out.println(p.getName()); // DanDanDan
```

The field is private, yet outside code can change it, because `StringBuilder` is mutable and its reference is shared.

#### Escaping reference on the way in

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

The constructor stores the caller's reference, so `sb` and `name` point to one object.

#### Escaping reference on the way out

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

`getName()` hands out the same reference, so `sb2` can change the field too.

#### Fixed with defensive copying

```java
Person(StringBuilder name) {
    this.name = new StringBuilder(name.toString()); // copy in
}

public StringBuilder getName() {
    return new StringBuilder(name.toString());      // copy out
}
```

With the same `main()` code, both lines now print `Dan`.

#### Stack and heap after the fix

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

Each copy is a separate object. The one held by `name` (2) stays `Dan`; 3 and 5 are temporary copies made for printing.

#### Summary

- Objects are created only from concrete classes.
- Java is always call-by-value, including for references.
- Protect mutable fields by copying them on the way in and on the way out.

## 