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

# Object-Oriented Programming concepts

The core OOPs concepts:

1. Object
2. Class
3. Abstraction
4. Encapsulation
5. Inheritance
6. Polymorphism

## Object

The Object is the real-time entity having some state and behavior. In Java, Object is an instance of 
the class having the instance variables like the **state** of the object and the **methods** as the behavior of 
the object. The object of a class can be created by using the `new` keyword in Java Programming language.

A class is a template or blueprint from which objects are created. So, an object is the instance(result) of a class.

Real-world examples of objects are a **pen, chair, table, keyboard, mouse,** etc. In Java programming, an object is a
physical as well as logical entity that has some state and behavior. For example, a dog is an object, its state is color, name, breed, etc., 
and behavior is barking, eating, wagging tail, etc.

### How to Declare, Create and Initialize an Object in Java

Let's create a simple `Animal` class which has name and college fields. Let's write a program to create declare, create and initialize a `Animal` object in Java.

```java
public class DefineClass {
    static class Animal{
        private String name;
        private int energy;

        public Animal(String name, int energy) {
            this.name = name;
            this.energy = energy;
        }

        public String getName() {
            return name;
        }

        public void setName(String name) {
            this.name = name;
        }

        public int getEnergy() {
            return energy;
        }

        public void setEnergy(int energy) {
            this.energy = energy;
        }
    }

    public static void main(String[] args) {
        Animal animal1 = new Animal("Animal 1", 10);
        Animal animal2 = new Animal("Animal 2", 20);
        Animal animal3 = new Animal("Animal 3", 30);
    }
}
```

```java
Animal animal1 = new Animal("Animal 1", 10);
Animal animal2 = new Animal("Animal 2", 20);
Animal animal3 = new Animal("Animal 3", 30);
```

Each of these statements has three parts (discussed in detail below):
1. **Declaration:** The code `Animal animal;` declarations that associate a variable name with an object type.
2. **Instantiation:** The `new` keyword is a Java operator that creates the object. 
3. **Initialization:** The `new` operator is followed by a call to a constructor, which initializes the new object.

## Class

A class is a group of objects which have common properties. It is a template or blueprint from which objects 
are created. In short, a class is the **specification or template of an object**.

```java
class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
}
```

Below diagram shows a `Animal` class which is a template to create three objects:

## Abstraction

`Abstraction` hides implementation details and exposes only essential functionality. 
It focuses on what an object does rather than how it performs an operation.

1. Reduces complexity by hiding unnecessary implementation details.
2. Improves code flexibility by allowing different implementations of common functionality.

`Abstraction` can be achieved with either 
1. Abstract classes
2. Interfaces.

### Abstract Class
An `abstract class` is declared using the `abstract` keyword and cannot be instantiated directly. 
It can contain abstract methods without a body and concrete methods with implementations.

1. Can define common fields, constructors and methods.
2. Allows subclasses to provide implementations for abstract methods.

```java
abstract class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food;
    }

    public void move() {
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    public abstract String makeSound();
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
```
**Explanation:** The `Animal` class declares the abstract `makeSound()` method and defines the concrete `eat()` and `move()` methods. 

The `Dog` class provides the implementation of `makeSound()`, while it also has its own unique behavior defined 
in the `fetch()` method. It accesses all operations through an `Animal` reference.

The `Cat` class also provides the implementation of `makeSound()` and it accesses all operations through an `Animal` reference.

### Interface
An `interface` defines a contract that implementing classes must follow. Interfaces can declare abstract methods and provide 
implementations through default, static and private methods.

1. A class uses the `implements` keyword to implement an `interface`.
2. A class can implement multiple interfaces.

```java
interface Animal{
    void eat(int food);
    void move();
    String makeSound();
}

class Dog extends Animal {
    private String name;
    private int energy;
    
    public Dog(String name) 
    { 
        this.name = name;
        this.energy = 20;
    }
    
    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    @Override
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food; 
    }

    @Override
    public void move() { 
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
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

class Cat extends Animal {
    private String name;
    private int energy;

    public Cat(String name) { 
        this.name = name;
        this.energy = 15; 
    }
    
    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    @Override
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food; 
    }

    @Override
    public void move() { 
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    @Override
    public String makeSound() { return "Meow!"; }
}
```

**Explanation:** The `Animal` interface declares the eat(), move(), and makeSound() methods without specifying their implementation. 
The `Dog` and `Cat` classes implement the methods, allowing the program to perform the operation through the `Animal` reference.

```{note}
Java 8 introduced default and static methods in interfaces. Java 9 introduced private methods to support code reuse within interfaces.
```

### Difference Between Abstract Class and Interface

| Abstract Class | Interface |
|---|---|
| Declared using `abstract class`. | Declared using `interface`. |
| Can contain abstract and concrete methods. | Can contain abstract, default, static and private methods. |
| Can have constructors and instance fields. | Cannot have constructors or instance fields. |
| A class can extend only one class. | A class can implement multiple interfaces. |
| Used to share common state and behavior. | Used to define contracts across classes. |

## Encapsulation

`Encapsulation` in Java is an OOP concept that combines data and related methods into a single class. 
It helps control how an object's internal state is accessed and modified.

1. Prevents unwanted direct access to internal data.
2. Allows data to be accessed or updated through defined methods.

### How Encapsulation is Achieved
Encapsulation is commonly implemented using the following steps:

1. Declare instance variables as `private` to restrict direct access from outside the class.
2. Provide `getter` and `setter` methods when external access or modification is required.
3. Add `validation` inside methods to ensure that only acceptable values are assigned.

```java
abstract class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food;
    }

    public void move() {
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    public abstract String makeSound();
}
```

Here `name` and `energy` are private. The only way to access them is through the public `getter` and `setter` 
methods. The `eat()` and `move()` methods enforce rules for modifying the `energy` field.

### The difference between Abstraction and Encapsulation

| Abstraction                                                                                        | Encapsulation                                                                                   |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| Focuses on hiding the implementation details and showing only the essential features of an object. | Focuses on bundling the data and methods that operate on the data within a single unit (class). |
| Used to reduce complexity and increase maintainability.                                            | Used to protect the internal state of an object from external interference.                     |
| Solves the problem in the design level                                                             | Solves the problem in the implementation level                                                  |

## Inheritance

`Inheritance` in Java is an OOP concept that allows a class to acquire accessible fields and methods from 
another class. It establishes a relationship between a `superclass` and a `subclass`.

1. Promotes `code reusability` by sharing common functionality across classes.
2. Allows `subclasses` to introduce new functionality or `override` inherited methods.

`Inheritance` - **IS-A** relationship between a **superclass** and its **subclasses**.

**Super Class:** The class whose features are inherited is known as a `superclass` 
(or a base class or a parent class).

**Sub Class:** The class that inherits the other class is known as a `subclass`
(or a derived class, extended class, or child class). 
The subclass can add its own fields and methods in addition to the superclass fields and methods.

```java
class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food;
    }

    public void move() {
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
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
```

## Polymorphism
`Polymorphism` in Java is an OOP concept that allows a single entity to take different underlying forms (data types). 
It enables objects of different classes to be treated as objects of a common superclass. 
The most common use of polymorphism in OOP is when a parent class reference is used to refer to a 
child class object.
1. Polymorphism means "many forms".
2. It allows the same method to exhibit different behaviors.
3. It is achieved through method overloading and method overriding.

**Example:** Consider a person who plays different roles in life, like a father, a husband, and an employee. 
Each of these roles defines different behaviors of the person depending on the object calling it.

### Types of Polymorphism in Java
In Java Polymorphism is mainly divided into two types:
1. Compile-time Polymorphism (Static Polymorphism) - method overloading
2. Runtime Polymorphism (Dynamic Polymorphism) - method overriding

#### Compile-time Polymorphism (Static Polymorphism) - method overloading
Compile-time polymorphism, occurs when the method to be executed is determined during compilation.
It is primarily achieved through `method overloading`.

1. The method to be executed is determined at compile time.
2. Improves readability and flexibility.

`Method overloading` allows multiple methods with the `same name` but `different parameter lists within 
the same class`. The compiler chooses the appropriate method based on the arguments passed. 
The parameters can differ in:

1. `Number` of parameters
2. `Data types` of parameters
3. `Order` of parameters

```java
class Dog {
    private String name;
    private int energy;

    public Dog(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food;
    }

    public void move() {
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    public String makeSound() { return "Woof!"; }

    public String makeSound(int times) {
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

public class Main {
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

The `makeSound()` method is `overloaded` with two versions: one that takes no parameters and another that 
takes an integer parameter to specify how many times the sound should be repeated.

```{note}
For simplicity, the above example uses only the `Dog` class to demonstrate method overloading.
```

#### Runtime Polymorphism (Dynamic Polymorphism) - method overriding

Runtime polymorphism occurs when the method call is resolved during program execution. 
It is achieved through `method overriding`.

1. The method to be executed is determined at runtime.
2. Depends on the actual object type.

`Method overriding` occurs when a `subclass` provides its own implementation of a method already defined 
in its `superclass`. The overridden method is selected based on the actual object created.

```java
abstract class Animal{
    private String name;
    private int energy;

    public Animal(String name, int energy) {
        this.name = name;
        this.energy = energy;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public int getEnergy() {
        return energy;
    }

    public void setEnergy(int energy) {
        this.energy = energy;
    }
    
    public void eat(int food) {
        if (food <= 0) throw new IllegalArgumentException("Food must be positive");
        energy += food;
    }

    public void move() {
        if (energy < 5) throw new IllegalStateException(name + " is too tired");
        energy -= 5;
    }

    public abstract String makeSound();
    public String makeSound(int times) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < times; i++) {
            sb.append(makeSound()).append(" ");
        }
        return sb.toString().trim();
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

public class Main {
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

**Explanation:** In the above example, the `Animal` class has an abstract method `makeSound()` and 
a concrete overloaded method `makeSound(int times)`. The `Dog` and `Cat` classes extend `Animal` and 
override `makeSound()` to return their own sounds ("Woof!" and "Meow!"). A reference of type `Animal` 
points to objects of type `Dog` and `Cat`, demonstrating runtime polymorphism (method overriding). 
When `makeSound()` is called, the JVM invokes the version in the object's actual class. The overloaded 
`makeSound(int times)` is written once in `Animal` and calls the overridden `makeSound()`, so it repeats 
the correct sound for each animal. The compiler chooses between `makeSound()` and `makeSound(int)` by their 
parameters, which is compile-time polymorphism (method overloading).

### Polymorphism - Method Overloading vs Method Overriding

| Method Overloading                                                                                                                                                           | Method Overriding                                                                                                             |
|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| Method overloading is used *to increase the readability* of the program.                                                                                                     | Method overriding is used *to provide the specific implementation* of the method that is already provided by its super class. |
| Method overloading is performed *within class*.                                                                                                                              | Method overriding occurs *in two classes* that have IS-A (inheritance) relationship.                                          |
| In case of method overloading, *parameter must be different*.                                                                                                                | In case of method overriding, *parameter must be same*.                                                                       |
| Method overloading is the example of *compile time polymorphism*.                                                                                                            | Method overriding is the example of *run time polymorphism*.                                                                  |
| In java, method overloading can't be done by changing only the return type of method. *Return type can be same/different* in overloading, but you must change the parameter. | *Return type must be same or covariant (changing return type to subclass type)* in method overriding.                         |