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

# SOLID Principles

The `SOLID` principles are five object-oriented design guidelines promoted by
Robert C. Martin to help developers write maintainable, scalable, and loosely coupled
software. `SOLID` is an acronym for the following five object-oriented design (OOD) principles:

1. S - Single-responsibility Principle
2. O - Open-closed Principle
3. L - Liskov Substitution Principle
4. I - Interface Segregation Principle
5. D - Dependency Inversion Principle

## S - Single-responsibility Principle

**Single-responsibility Principle (SRP)** states:
> A class should have one and only one reason to change, meaning that it should perform only one job.

For example, consider an application that takes a collection of shapes (circles and squares) and calculates the sum of their areas.

First, create the shape classes and use their constructors to set the required parameters.

For a square, you need to know the `length` of a side:

```java
class Square
{
    public double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }
}
```

For a circle, you need to know the `radius`:

```java
class Circle
{
    public double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }
}
```

Next, create the `AreaCalculator` class, which contains the logic for summing the areas of all the provided shapes. The area of a square is its side length squared, and the area of a circle is pi multiplied by its radius squared.

```java
class AreaCalculator {
    protected final List<Object> shapes;

    public AreaCalculator() {
        this(new ArrayList<>());
    }

    public AreaCalculator(List<Object> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (Object shape : shapes) {
            if (shape instanceof Square square) {
                total += Math.pow(square.getLength(), 2);
            } else if (shape instanceof Circle circle) {
                total += Math.PI * Math.pow(circle.getRadius(), 2);
            }
        }
        return total;
    }

    public String output() {
        return "Sum of the areas of provided shapes: " + sum();
    }
}
```

To use the `AreaCalculator` class, instantiate it with a list of shapes and display the output.

The following example uses a collection of three shapes:

1. A circle with a radius of 2
2. A square with a side length of 5
3. A second square with a side length of 6

```java
package com.dpp.solid.srp.srp_not_applied;

import java.util.ArrayList;
import java.util.List;

public class SRPNotApplied {
    public static void main(String[] args) {
        List<Object> shapes = List.of(new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        System.out.println(calculator.output());
    }
}
```

The program produces the following output:

```text
Sum of the areas of provided shapes: 73.56637061435917
```

As designed above, the `AreaCalculator` class violates the Single Responsibility Principle (SRP) because it has two responsibilities:

1. **Calculation:** It calculates the areas of the shapes in its `sum()` method.
2. **Presentation:** It formats the output (for example, as HTML, JSON, or plain text) in its `output()` method.

To apply SRP, move the output logic from the `output()` method into a separate class called `Outputter`:

```java
class Outputter
{
    public String json(double value) {
        return "{\"sum\":" + value + "}";
    }

    public String html(double value) {
        return String.join("",
                "<p>",
                "Sum of the areas of provided shapes: ",
                String.valueOf(value),
                "</p>"
        );
    }
}
```

Now, `AreaCalculator` and `Outputter` each have a single responsibility:
1. `AreaCalculator` calculates the sum of the areas.
2. `Outputter` prepares the output string.

The corresponding `main` method is shown below:

```java
package com.dpp.solid.srp.srp_applied;

import java.util.ArrayList;
import java.util.List;

public class SRPApplied {
    public static void main(String[] args) {
        List<Object> shapes = List.of(new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

The program produces the following output:


```text
{"sum":73.56637061435917}
<p>Sum of the areas of provided shapes: 73.56637061435917</p>
```

Even after this separation, the `sum()` method of `AreaCalculator` still has more than one responsibility:
1. It calculates the area of each shape.
2. It iterates over the shapes and adds up their areas.

To apply SRP further, add an `area()` method to both `Square` and `Circle`, so that each class calculates
its own area.

The updated `Square` class:
```java
class Square
{
    public double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    public double area(){
        return Math.pow(this.length, 2);
    }
}
```

The updated `Circle` class:
```java
class Circle
{
    public double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }
}
```

The updated `AreaCalculator` class:

```java
class AreaCalculator {
    protected final List<Object> shapes;

    public AreaCalculator() {
        this(new ArrayList<>());
    }

    public AreaCalculator(List<Object> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (Object shape : shapes) {
            if (shape instanceof Square square) {
                total += square.area();
            } else if (shape instanceof Circle circle) {
                total += circle.area();
            }
        }
        return total;
    }
}
```

The rest of the code remains the same.

## O - Open-Closed Principle

**Open-closed Principle (OCP)** states:
> Objects or entities should be open for extension but closed for modification.

In other words, you should be able to extend the behavior of a class without modifying the class itself.

Let's revisit the `AreaCalculator` class from the previous section, after applying SRP, and focus on its `sum()` method:

```java
class AreaCalculator {
    protected final List<Object> shapes;

    public AreaCalculator() {
        this(new ArrayList<>());
    }

    public AreaCalculator(List<Object> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (Object shape : shapes) {
            if (shape instanceof Square square) {
                total += square.area();
            } else if (shape instanceof Circle circle) {
                total += circle.area();
            }
        }
        return total;
    }
}
```

Suppose a user wants to calculate the sum of the areas of additional shapes, such as triangles, pentagons, and hexagons. You would have to edit this class repeatedly and add more `if`/`else` blocks, which violates the Open-closed Principle.

Instead, we need to iterate over the shapes without using `if`/`else` statements to determine the type of each one.
We can achieve this with a `Shape` interface, which allows us to treat all shapes uniformly.

Define an interface `Shape` with an interface function `area()`:

```java
interface Shape{
    double area();
}
```

Then, make the `Square` class implement `Shape` and implement the `area()` function:

```java
class Square implements Shape
{
    public double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    public double area(){
        return Math.pow(this.length, 2);
    }
}
```

Similarly, make the `Circle` class implement `Shape` and implement the `area()` function:

```java
class Circle implements Shape
{
    public double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }
}
```

Modify the `AreaCalculator` class to work with different types of `Shape` objects:
1. Change `List<Object>` to `List<Shape>`.
2. Update the second constructor to accept a `List<Shape>`.
3. Update the `for` loop in the `sum()` method to iterate over `Shape` objects instead of `Object` instances.
4. Replace the `if`/`else` checks and individual area calls with a single statement, `total += shape.area()`. Java will
dynamically invoke the appropriate `area()` method and return the calculated value.

```java
class AreaCalculator {
    protected final List<Shape> shapes;

    public AreaCalculator() {
        this(new ArrayList<>());
    }

    public AreaCalculator(List<Shape> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (Shape shape : shapes) {
            total += shape.area();
        }
        return total;
    }
}
```

In the `main` method, change `List<Object> shapes` to `List<Shape> shapes`:
```java
public class OCPApplied {
    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

Now, to add a new type of shape, such as `Rectangle`, we only need to create a new class that implements `Shape` and
implements its `area()` function. We no longer need to modify the `AreaCalculator` class.

```java
class Rectangle implements Shape {
    public double length;
    public double width;

    public Rectangle(double length, double width) {
        this.length = length;
        this.width = width;
    }

    public double area(){
        return this.length * this.width;
    }
}
```

Then, add `new Rectangle(10, 20)` to the list of shapes in the `main` method:
```java
public class OCPApplied {
    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Rectangle(10, 20), new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

The program produces the following output:

```text
{"sum":273.5663706143592}
<p>Sum of the areas of provided shapes: 273.5663706143592</p>
```

With these changes, the design satisfies the Open-closed Principle.

## L - Liskov Substitution Principle

**Liskov Substitution Principle** states:
> Every subclass or derived class should be substitutable for their base or parent class.

The `Shape` interface promises that every subclass can return an area. But let's say we have a Line class 
that `implements` Shape. A line has no area, so it cannot implement the `area()` method. This violates the 
Liskov Substitution Principle because the `Line` class cannot be substituted for the `Shape` class.

```java
class Line implements Shape {
    public double length;

    public Line(double length) {
        this.length = length;
    }

    @Override
    public double area() {
        throw new UnsupportedOperationException("A line has no area");
    }
}
```
This compiles, but calculator.sum() crashes as soon as the list contains a `Line`. So `Line` is not a valid substitute for `Shape`.
Now running main with a `Line` object will throw an exception:

```java
public class LSPNotApplied {
    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Line(10), new Rectangle(10, 20), new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

Generates output

```text
Exception in thread "main" java.lang.UnsupportedOperationException: A line has no area
	at com.dpp.solid.lsp.lsp_not_applied.Line.area(LSPNotApplied.java:19)
	at com.dpp.solid.lsp.lsp_not_applied.AreaCalculator.sum(LSPNotApplied.java:87)
	at com.dpp.solid.lsp.lsp_not_applied.LSPNotApplied.main(LSPNotApplied.java:113)
```

The fix is to create a new interface called `ShapeWithArea` that extends `Shape` and adds the `area()` method. 
```java
interface Shape{
}

interface ShapeWithArea extends Shape{
    double area();
}
```
Then, only shapes that have an area(`Rectangle`, `Circle`, `Square`) will extend `ShapeWithArea` and `Line` will implement `Shape`. 
The `AreaCalculator` class will then only accept a list of `ShapeWithArea` objects, ensuring that all 
shapes in the list have an area and can be substituted for the `ShapeWithArea` interface.

```java
class AreaCalculator {
    protected final List<ShapeWithArea> shapes;

    public AreaCalculator() {
        this(new ArrayList<>());
    }

    public AreaCalculator(List<ShapeWithArea> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (ShapeWithArea shape : shapes) {
            total += shape.area();
        }
        return total;
    }
}
```

And the `main` method will now only create shapes that have an area:

```java
public class LSPApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> shapes = List.of(new Rectangle(10, 20), new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

That satisfies the Liskov substitution principle.

## I - Interface Segregation Principle

**Interface Segregation Principle** states:
> A client should never be forced to implement an interface that it doesn’t use, or clients shouldn’t be forced to depend on methods they do not use.

This principle emphasizes that large, general-purpose interfaces should be broken down into smaller, more specific ones. This way, client classes only need to know about the methods that are relevant to them.

Continuing from the previous `ShapeInterface` example, let’s consider a scenario where you need to support new three-dimensional shapes of `Cuboid` and `Spheroid`, and these shapes will need to also calculate both `area` and `volume`.

Let’s consider what would happen if you were to modify the `ShapeInterface` to add another contract: