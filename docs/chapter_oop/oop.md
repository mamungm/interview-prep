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

# Object-Oriented Programming Concepts

Object-Oriented Programming (OOP) is built on six core concepts:

1. Object
2. Class
3. Abstraction
4. Encapsulation
5. Inheritance
6. Polymorphism

[`Source code of OOP`](https://github.com/mamungm/interview-prep-code/tree/main/src/main/java/com/bondsoftltd/interview_prep/chapter_oop/oop)

## Object

An object is an entity that has state and behavior. In Java, an object is an instance of a class. Its instance
variables hold its **state**, and its **methods** define its **behavior**. Objects are typically created with
the `new` keyword.

An object may represent something physical, such as a **pen, chair, table, keyboard,** or **mouse**, or something
logical, such as a bank account. A dog, for example, can be modeled as an object whose state includes its name,
color, and breed, and whose behavior includes barking, eating, and wagging its tail.

### Declaring, Creating, and Initializing an Object

The following program defines a simple `Animal` class with `name` and `energy` fields, then declares, creates,
and initializes three `Animal` objects.

```java
public class Object {
    static class Animal{
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        @Override
        public String toString() {
            return "Animal name - " + name + " with energy - " + energy;
        }
    }

    public static void main(String[] args) {
        Animal animal1 = new Animal("Animal 1", 10);
        Animal animal2 = new Animal("Animal 2", 20);
        Animal animal3 = new Animal("Animal 3", 30);

        System.out.println(animal1);
        System.out.println(animal2);
        System.out.println(animal3);
    }
}
```

```text
Animal name - Animal 1 with energy - 10
Animal name - Animal 2 with energy - 20
Animal name - Animal 3 with energy - 30
```

The three object creation statements are shown below:

```java
Animal animal1 = new Animal("Animal 1", 10);
Animal animal2 = new Animal("Animal 2", 20);
Animal animal3 = new Animal("Animal 3", 30);
```

Each statement consists of three parts:

1. **Declaration:** `Animal animal1` associates a variable name with an object type.
2. **Instantiation:** The `new` operator creates the object.
3. **Initialization:** The constructor call that follows `new` initializes the new object.

## Class

A class is a type that defines the state and behavior shared by its objects. It serves as the
**blueprint or template** from which objects are created.

```java
public class Class {
    static class Animal{
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }
    }
}
```

This single `Animal` class can be used to create any number of objects, such as `animal1`, `animal2`,
and `animal3`.

## Abstraction

Abstraction hides implementation details and exposes only essential functionality. It focuses on *what* an
object does rather than *how* it does it. Abstraction:

1. Reduces complexity by hiding unnecessary details.
2. Improves flexibility by allowing common functionality to have different implementations.

Java supports abstraction through:

1. Abstract classes
2. Interfaces

### Abstract Class

An abstract class is declared with the `abstract` keyword and cannot be instantiated directly. It can contain
both abstract methods, which have no body, and concrete methods, which are fully implemented. An abstract class:

1. Can define common fields, constructors, and methods.
2. Requires its concrete subclasses to implement all inherited abstract methods.

```java
public class AbstractClass{
    abstract class Animal {
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        public abstract String makeSound();

        @Override
        public String toString() {
            return "Animal name - " + name + " with energy - " + energy;
        }
    }

    class Dog extends Animal {
        public Dog(String name) { super(name, 20); }

        @Override
        public String makeSound() { return "Woof!"; }

        public void fetch()
        {
            // Dog-only behaviour
            System.out.println(getName() + " fetches the ball");
        }
    }

    class Cat extends Animal {
        public Cat(String name) { super(name, 15); }

        @Override
        public String makeSound() { return "Meow!"; }
    }

    public void main(String[] args) {
        Animal animal1 = new Dog("Dog 1");
        Animal animal2 = new Cat("Cat 2");
        Animal animal3 = new Dog("Dog 3");

        System.out.println(animal1);
        System.out.println(animal2);
        System.out.println(animal3);
    }
}
```

```text
Animal name - Dog 1 with energy - 20
Animal name - Cat 2 with energy - 15
Animal name - Dog 3 with energy - 20
```

**Explanation:** The `Animal` class declares the abstract method `makeSound()` and implements the concrete
methods `eat()` and `move()`.

The `Dog` class implements `makeSound()` and adds its own behavior through the `fetch()` method. The `Cat` class
also implements `makeSound()`. The operations declared in `Animal` can be called through an `Animal` reference,
whereas `fetch()` requires a `Dog` reference.

### Interface

An interface defines a contract that implementing classes must fulfill. In addition to abstract methods, it can
provide default, static, and private methods with implementations.

1. A class uses the `implements` keyword to implement an interface.
2. A class can implement multiple interfaces.

```java
public class Interface {
    interface Animal{
        String getName();
        int getEnergy();
        void eat(int food);
        void move();
        String makeSound();
    }

    class Dog implements Animal {
        private String name;
        private int energy;

        public Dog(String name)
        {
            setName(name);
            setEnergy(20);
        }

        @Override
        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        @Override
        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        @Override
        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        @Override
        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        @Override
        public String makeSound() { return "Woof!"; }

        public void fetch()
        {
            // Dog-only behaviour
            System.out.println(getName() + " fetches the ball");
        }
    }

    class Cat implements Animal {
        private String name;
        private int energy;

        public Cat(String name) {
            setName(name);
            setEnergy(15);
        }

        @Override
        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        @Override
        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        @Override
        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        @Override
        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        @Override
        public String makeSound() { return "Meow!"; }
    }

    public void main(String[] args) {
        Animal animal1 = new Dog("Dog 1");
        Animal animal2 = new Cat("Cat 2");
        Animal animal3 = new Dog("Dog 3");

        Animal[] array = {animal1, animal2, animal3};
        for(Animal animal : array){
            animal.eat(20);
            System.out.println("After eating energy of " + animal.getName() + " is " + animal.getEnergy());
            animal.move();
            System.out.println("Moving makes the energy to " + animal.getEnergy());
            System.out.println("Making sound " + animal.makeSound());
        }
    }
}
```

```text
After eating energy of Dog 1 is 40
Moving makes the energy to 35
Making sound Woof!
After eating energy of Cat 2 is 35
Moving makes the energy to 30
Making sound Meow!
After eating energy of Dog 3 is 40
Moving makes the energy to 35
Making sound Woof!
```

**Explanation:** The `Animal` interface declares the `getName()`, `eat()`, `move()`, and `makeSound()` methods
without implementing them. The `Dog` and `Cat` classes provide the implementations, so a program can invoke these
operations through an `Animal` reference.

```{note}
Java 8 introduced default and static methods in interfaces. Java 9 added private methods, which allow code to be
reused within an interface.
```

### Abstract Class vs. Interface

| Abstract Class                             | Interface                                                   |
|--------------------------------------------|-------------------------------------------------------------|
| Declared with `abstract class`.            | Declared with `interface`.                                  |
| Can contain abstract and concrete methods. | Can contain abstract, default, static, and private methods. |
| Can have constructors and instance fields. | Cannot have constructors or instance fields.                |
| A class can extend only one class.         | A class can implement multiple interfaces.                  |
| Used to share common state and behavior.   | Used to define contracts across classes.                    |

## Encapsulation

Encapsulation combines data and the methods that operate on it within a single class, and controls how an
object's internal state is accessed and modified. Encapsulation:

1. Prevents unwanted direct access to internal data.
2. Ensures that data is read and updated only through defined methods.

### Implementing Encapsulation

Encapsulation is commonly implemented as follows:

1. Declare instance variables as `private` to restrict direct access from outside the class.
2. Provide getter and setter methods only where external access or modification is required.
3. Validate input within methods so that only acceptable values are assigned.

```java
public class Encapsulation {
    abstract class Animal{
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        public abstract String makeSound();
    }

    class Dog extends Animal {

        public Dog(String name)
        {
            super(name, 20);
        }

        @Override
        public String makeSound() { return "Woof!"; }
    }

    class Cat extends Animal {

        public Cat(String name) {
            super(name, 15);
        }

        @Override
        public String makeSound() { return "Meow!"; }
    }

    public void main(String[] args) {
        Animal animal1 = new Dog("Dog 1");
        Animal animal2 = new Cat("Cat 2");
        Animal animal3 = new Dog("Dog 3");

        Animal[] array = {animal1, animal2, animal3};
        int count = 1;
        for(Animal animal : array){
            String prevName = animal.getName();
            animal.setName("animal " + count++);
            System.out.println(prevName + " set name to " + animal.getName());
            animal.eat(20);
            System.out.println("After eating energy of " + animal.getName() + " is " + animal.getEnergy());
            animal.move();
            System.out.println("Moving makes the energy to " + animal.getEnergy());
            System.out.println("Making sound " + animal.makeSound());
        }
    }
}
```

```text
Dog 1 set name to animal 1
After eating energy of animal 1 is 40
Moving makes the energy to 35
Making sound Woof!
Cat 2 set name to animal 2
After eating energy of animal 2 is 35
Moving makes the energy to 30
Making sound Meow!
Dog 3 set name to animal 3
After eating energy of animal 3 is 40
Moving makes the energy to 35
Making sound Woof!
```

**Explanation:** The `name` and `energy` fields are private, so code outside the class can access them only through
its methods. The setters reject blank names and negative energy values, and the constructor applies the same
checks by calling them. The setters are declared `final` so that subclasses cannot bypass this validation. The
`eat()` and `move()` methods enforce the rules for changing `energy`.

### Abstraction vs. Encapsulation

| Abstraction                                                                      | Encapsulation                                                          |
|----------------------------------------------------------------------------------|------------------------------------------------------------------------|
| Hides implementation details and shows only the essential features of an object. | Bundles data and the methods that operate on it within a single class. |
| Reduces complexity and improves maintainability.                                 | Protects an object's internal state from external interference.        |
| Addresses problems at the design level.                                          | Addresses problems at the implementation level.                        |

## Inheritance

Inheritance allows one class to acquire the accessible fields and methods of another. It establishes an **IS-A**
relationship between a superclass and its subclasses. Inheritance:

1. Promotes code reuse by sharing common functionality across classes.
2. Allows subclasses to add new functionality or override inherited methods.

**Superclass:** The class whose features are inherited, also called the base class or parent class.

**Subclass:** The class that inherits from another class, also called the derived class or child class. A subclass
can declare its own fields and methods in addition to those it inherits.

```java
public class Inheritance {
    class Animal{
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        public String makeSound(){
            return "Some generic animal sound";
        }
    }

    class Dog extends Animal {
        public Dog(String name) { super(name, 20); }

        @Override
        public String makeSound() { return "Woof!"; }

        public void fetch()
        {
            // Dog-only behaviour
            System.out.println(getName() + " fetches the ball");
        }
    }

    class Cat extends Animal {
        public Cat(String name) { super(name, 15); }

        @Override
        public String makeSound() { return "Meow!"; }
    }

    public void main(String[] args) {
        Animal animal1 = new Dog("Dog 1");
        Animal animal2 = new Cat("Cat 2");
        Animal animal3 = new Dog("Dog 3");

        Animal[] array = {animal1, animal2, animal3};
        int count = 1;
        for(Animal animal : array){
            String prevName = animal.getName();
            animal.setName("animal " + count++);
            System.out.println(prevName + " set name to " + animal.getName());
            animal.eat(20);
            System.out.println("After eating energy of " + animal.getName() + " is " + animal.getEnergy());
            animal.move();
            System.out.println("Moving makes the energy to " + animal.getEnergy());
            if(animal instanceof Dog){
                ((Dog)animal).fetch();
            }
            System.out.println("Making sound " + animal.makeSound());
        }
    }
}
```

```text
Dog 1 set name to animal 1
After eating energy of animal 1 is 40
Moving makes the energy to 35
animal 1 fetches the ball
Making sound Woof!
Cat 2 set name to animal 2
After eating energy of animal 2 is 35
Moving makes the energy to 30
Making sound Meow!
Dog 3 set name to animal 3
After eating energy of animal 3 is 40
Moving makes the energy to 35
animal 3 fetches the ball
Making sound Woof!
```

## Polymorphism

Polymorphism, meaning "many forms," allows objects of different classes to be treated as objects of a common
supertype. Its most common use is a superclass reference that refers to a subclass object. Polymorphism:

1. Allows the same method name to exhibit different behaviors.
2. Is commonly demonstrated through method overloading and method overriding.

**Analogy:** A person may be a parent, a spouse, and an employee. The same person behaves differently depending on
the role and context.

### Types of Polymorphism

Java polymorphism is mainly divided into two types:

1. Compile-time (static) polymorphism, achieved through method overloading.
2. Runtime (dynamic) polymorphism, achieved through method overriding.

#### Compile-Time Polymorphism: Method Overloading

Compile-time polymorphism occurs when the compiler determines which method signature to call. It is primarily
achieved through method overloading, which improves readability and flexibility.

Method overloading allows multiple methods to share the **same name** while having **different parameter lists**.
The methods can be declared in the same class, or a subclass can overload an inherited method. The compiler selects
the appropriate method based on the arguments. Parameter lists can differ in:

1. The number of parameters
2. The data types of the parameters
3. The order of the parameter types

```java
public class Polymorphism {
    static class Dog {
        private String name;
        private int energy;

        public Dog(String name, int energy) {
            setName(name);
            setEnergy(energy);
        }

        public String getName() {
            return name;
        }

        public final void setName(String name) {
            if (name == null || name.isBlank())
                throw new IllegalArgumentException("Name is required");
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public final void setEnergy(int energy) {
            if (energy < 0)
                throw new IllegalArgumentException("Energy cannot be negative");
            this.energy = energy;
        }

        public void eat(int food) {
            if (food <= 0)
                throw new IllegalArgumentException("Food must be positive");
            energy = Math.addExact(energy, food);
        }

        public void move() {
            if (energy < 5)
                throw new IllegalStateException(name + " is too tired");
            energy -= 5;
        }

        public String makeSound() { return "Woof!"; }

        public String makeSound(int times) {
            if (times < 1)
                throw new IllegalArgumentException("Times must be positive");
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < times; i++) {
                sb.append("Woof! ");
            }
            return sb.toString().trim();
        }

        public void fetch()
        {
            System.out.println(getName() + " fetches the ball");
        }
    }

    public static void main(String[] args) {
        Dog dog = new Dog("Rex", 10);

        dog.eat(10);
        dog.move();

        dog.fetch();

        System.out.println(dog.getName() + " says " + dog.makeSound());
        System.out.println(dog.getName() + " says " + dog.makeSound(3));
    }
}
```

```text
Rex fetches the ball
Rex says Woof!
Rex says Woof! Woof! Woof!
```

The `makeSound()` method is overloaded with two versions: one takes no parameters, and the other takes an integer
that specifies how many times to repeat the sound.

```{note}
For simplicity, this example uses only the `Dog` class to demonstrate method overloading.
```

#### Runtime Polymorphism: Method Overriding

Runtime polymorphism occurs when a method call is resolved during program execution. It is achieved through method
overriding, in which a subclass provides its own implementation of a method defined in its superclass. The version
that runs depends on the actual type of the object, not the type of the reference.

```java
abstract class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        setName(name);
        setEnergy(energy);
    }

    public String getName() {
        return name;
    }

    public final void setName(String name) {
        if (name == null || name.isBlank())
            throw new IllegalArgumentException("Name is required");
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public final void setEnergy(int energy) {
        if (energy < 0)
            throw new IllegalArgumentException("Energy cannot be negative");
        this.energy = energy;
    }

    public void eat(int food) {
        if (food <= 0)
            throw new IllegalArgumentException("Food must be positive");
        energy = Math.addExact(energy, food);
    }

    public void move() {
        if (energy < 5)
            throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    public abstract String makeSound();
    public String makeSound(int times) {
        if (times < 1)
            throw new IllegalArgumentException("Times must be positive");
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < times; i++) {
            sb.append(makeSound()).append(" ");
        }
        return sb.toString().trim();
    }
}

public class RuntimePolymorphism {
    static class Dog extends Animal {
        public Dog(String name) { super(name, 20); }

        @Override
        public String makeSound() { return "Woof!"; }

        public void fetch()
        {
            // Dog-only behaviour
            System.out.println(getName() + " fetches the ball");
        }
    }

    static class Cat extends Animal {
        public Cat(String name) { super(name, 15); }

        @Override
        public String makeSound() { return "Meow!"; }
    }

    public static void main(String[] args) {
        Animal dog = new Dog("Rex");
        Animal cat = new Cat("Luna");

        dog.eat(10);
        dog.move();
        ((Dog) dog).fetch();   // fetch() exists only on Dog, so a cast is needed

        // Overriding in action: same call, behaviour depends on the real object
        for (Animal a : new Animal[]{dog, cat}) {
            System.out.println(a.getName() + " says " + a.makeSound());
            System.out.println(a.getName() + " says " + a.makeSound(3));
        }
    }
}
```

```text
Rex fetches the ball
Rex says Woof!
Rex says Woof! Woof! Woof!
Luna says Meow!
Luna says Meow! Meow! Meow!
```

**Explanation:** The `Animal` class declares the abstract method `makeSound()` and implements the overloaded method
`makeSound(int times)`. The `Dog` and `Cat` classes override `makeSound()` to return their own sounds.

When `makeSound()` is called through an `Animal` reference, the JVM invokes the version defined in the object's
actual class. This is runtime polymorphism. Because `makeSound(int times)` calls the overridden method, it needs to
be written only once and still repeats the correct sound for each animal. The compiler chooses between
`makeSound()` and `makeSound(int)` based on the arguments, which is compile-time polymorphism.

### Method Overloading vs. Method Overriding

| Method Overloading                                                            | Method Overriding                                                          |
|-------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| Improves the readability of a program.                                        | Provides a specific implementation of an inherited method.                 |
| Can occur within a class or in a subclass.                                    | Occurs between classes in an IS-A relationship.                            |
| Parameter lists must differ.                                                  | Parameter lists must be the same.                                          |
| An example of compile-time polymorphism.                                      | An example of runtime polymorphism.                                        |
| Return types may differ, but changing only the return type is not sufficient. | The return type must be the same or covariant (a subtype of the original). |
