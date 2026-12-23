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
| **Heap** | All objects |
| **Stack** | Method frames: local primitives and references |
| **Metaspace** | Class information: bytecode, constant pool, annotations |
| **Runtime constant pool** | A class's constants and symbolic names (part of the method area) |
| **PC register** | Address of the instruction the thread is running |
| **Native method stack** | Frames for non-Java code, such as C |

> **Metaspace** replaced **PermGen** in Java 8.

### Variables

- **Primitives (8):** `byte`, `short`, `int`, `long`, `float`, `double`, `char`, `boolean`. The variable holds the value itself.
- **References:** class, array, interface or `null`. The variable holds the location of an object.
- **Wrappers** (`Integer`, `Boolean`, ...) are objects, so they live on the heap.

### The stack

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

### The heap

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

A primitive declared **inside a method** is on the stack. A primitive that is a **field of an object** is on the heap, inside that object (explained in Chapter 2).

### Common errors

| Error | Cause |
|---|---|
| `StackOverflowError` | A thread's stack is full, often from endless recursion |
| `OutOfMemoryError` | No room on the heap, or no room to create a stack for a new thread |

### Quick recap

- **Stack:** method calls and local variables, private to each thread.
- **Heap:** objects, shared by all threads.
- **Metaspace:** class information, shared by all threads.

### Interview traps

- Java passes **everything by value**. For objects, the value passed is a copy of the reference.
- The book lists static variables under the method area. In HotSpot (Java 8 and later), their values are actually stored on the **heap**.