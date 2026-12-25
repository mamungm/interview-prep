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

## Primitives and Wrapper Classes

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

## Creating Objects in Java

- **Object:** a bundle of values, created from a class.
- **`new` keyword:** creates the object on the heap.

~~~java
Person p = new Person();
~~~

Here, `p` is a reference to the new `Person` object. As a local variable, `p` is on the stack.

## Storing Objects on the Heap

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

## Exploring the Metaspace

- **Holds:** the class metadata needed at runtime.
- **Specification:** it is HotSpot's implementation of the method area.
- **History:** replaced PermGen in Java 8.
- **Metadata includes:** the internal class structure (`Klass`), method bytecode, the constant pool and annotations.

## Chapter Summary

- **Computer memory:** programs run in main memory (mainly RAM), not in storage.
- **JVM components:** class loader, runtime data areas and execution engine.
- **Runtime data areas:** heap, stack, method area, PC register and native method stack.
- **Stack:** method frames, private to each thread.
- **Heap:** objects, shared across the application.
- **Metaspace:** class metadata.

