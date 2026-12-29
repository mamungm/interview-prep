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

The `SOLID` principles are five object-oriented design guidelines, popularized by
Robert C. Martin, that help developers build maintainable, scalable, and loosely coupled
software. `SOLID` is an acronym for the following five object-oriented design (OOD) principles:

1. S - Single-responsibility Principle
2. O - Open-closed Principle
3. L - Liskov Substitution Principle
4. I - Interface Segregation Principle
5. D - Dependency Inversion Principle

The examples in this chapter are written in Java 16 or later (they use `instanceof` pattern matching) and
evolve step by step: each section starts from the code at the end of the previous one, unless stated otherwise.
For brevity, `package` and `import` lines (such as `java.util.List`) are omitted from the class snippets.

## S - Single-responsibility Principle

The **Single-responsibility Principle (SRP)** states:
> A class should have one, and only one, reason to change, meaning that it should have only one job.

For example, consider an application that accepts a collection of shapes (circles and squares) and calculates the sum of their areas.

First, create the shape classes and use their constructors to initialize the required parameters.

A square is defined by the `length` of its side:

```java
class Square
{
    private final double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }
}
```

A circle is defined by its `radius`:

```java
class Circle
{
    private final double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }
}
```

Next, create the `AreaCalculator` class, which contains the logic for summing the areas of all the supplied shapes. The area of a square is the square of its side length, and the area of a circle is pi multiplied by the square of its radius.

```java
class AreaCalculator {
    private final List<Object> shapes;

    public AreaCalculator(List<Object> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (Object shape : shapes) {
            if (shape instanceof Square square) {
                total += square.getLength() * square.getLength();
            } else if (shape instanceof Circle circle) {
                total += Math.PI * circle.getRadius() * circle.getRadius();
            } else {
                throw new IllegalArgumentException("Unrecognized Type, " +
                        "not an instance of Square or Circle");
            }
        }
        return total;
    }

    public String output() {
        return "Sum of the areas of provided shapes: " + sum();
    }
}
```

To use the `AreaCalculator` class, instantiate it with a list of shapes and display the result.

The following example uses a collection of three shapes:

1. A circle with a radius of 2
2. A square with a side length of 5
3. A second square with a side length of 6

```java
package com.dpp.solid.srp.srp_not_applied;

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

As designed above, the `AreaCalculator` class violates the Single-responsibility Principle because it has two responsibilities:

1. **Calculation:** It calculates the areas of the shapes in its `sum()` method.
2. **Presentation:** It formats the result in its `output()` method. Supporting additional formats, such as HTML or JSON, would require modifying this class.

```{mermaid}
:caption: SRP violated: one class calculates and formats

classDiagram
    direction TB
    class AreaCalculator {
        -List~Object~ shapes
        +sum() double
        +output() String
    }
    class Square {
        -double length
        +getLength() double
    }
    class Circle {
        -double radius
        +getRadius() double
    }
    AreaCalculator ..> Square : instanceof
    AreaCalculator ..> Circle : instanceof
```

To apply SRP, move the presentation logic from the `output()` method into a separate class named `Outputter`:

```java
class Outputter
{
    public String json(double value) {
        return "{\"sum\":" + value + "}";
    }

    public String html(double value) {
        return "<p>Sum of the areas of provided shapes: " + value + "</p>";
    }
}
```

The responsibilities are now divided between the two classes:

1. `AreaCalculator` calculates the sum of the areas.
2. `Outputter` formats the result for presentation.

The corresponding `main` method is shown below:

```java
package com.dpp.solid.srp.srp_applied;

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

Even after this separation, the `sum()` method of `AreaCalculator` still handles more than one responsibility:

1. It calculates the area of each shape.
2. It iterates over the shapes and totals their areas.

To apply SRP further, add an `area()` method to both `Square` and `Circle` so that each class is responsible for
calculating its own area.

The updated `Square` class:

```java
class Square
{
    private final double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    public double area() {
        return this.length * this.length;
    }
}
```

The updated `Circle` class:

```java
class Circle
{
    private final double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    public double area() {
        return Math.PI * (this.radius * this.radius);
    }
}
```

The updated `AreaCalculator` class:

```java
class AreaCalculator {
    private final List<Object> shapes;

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
            } else {
                throw new IllegalArgumentException("Unrecognized Type, " +
                        "not an instance of Square or Circle");
            }
        }
        return total;
    }
}
```

The remainder of the code is unchanged.

```{mermaid}
:caption: SRP applied: one job per class

classDiagram
    direction TB
    class AreaCalculator {
        -List~Object~ shapes
        +sum() double
    }
    class Outputter {
        +json(double value) String
        +html(double value) String
    }
    class Square {
        -double length
        +getLength() double
        +area() double
    }
    class Circle {
        -double radius
        +getRadius() double
        +area() double
    }
    class SRPApplied {
        +main(String[] args)$ void
    }
    SRPApplied ..> AreaCalculator : uses
    SRPApplied ..> Outputter : uses
    AreaCalculator ..> Square : instanceof
    AreaCalculator ..> Circle : instanceof
```

## O - Open-closed Principle

The **Open-closed Principle (OCP)** states:
> Software entities should be open for extension but closed for modification.

In other words, it should be possible to extend the behavior of a class without modifying its existing source code.

Consider the `AreaCalculator` class from the previous section, after SRP has been applied, with particular attention to its `sum()` method:

```java
class AreaCalculator {
    private final List<Object> shapes;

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
            } else {
                throw new IllegalArgumentException("Unrecognized Type, " +
                        "not an instance of Square or Circle");
            }
        }
        return total;
    }
}
```

Suppose a user wants to include additional shapes, such as triangles, pentagons, and hexagons, in the total. Each new shape would require editing this class and adding another `if`/`else` branch, which violates the Open-closed Principle. Until that edit is made, the `else` branch rejects the new shape at runtime.

```{mermaid}
:caption: OCP violated: every new shape edits AreaCalculator

classDiagram
    direction TB
    class AreaCalculator {
        -List~Object~ shapes
        +sum() double
    }
    class Square {
        +area() double
    }
    class Circle {
        +area() double
    }
    AreaCalculator ..> Square : if instanceof
    AreaCalculator ..> Circle : else if instanceof
```

Instead, the calculator should iterate over the shapes without using `if`/`else` statements to determine the type of each one.
A `Shape` interface makes this possible by allowing all shapes to be treated uniformly.

Define a `Shape` interface that declares an `area()` method:

```java
interface Shape {
    double area();
}
```

Next, update the `Square` class to implement the `Shape` interface and its `area()` method:

```java
class Square implements Shape
{
    private final double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    @Override
    public double area() {
        return this.length * this.length;
    }
}
```

Similarly, update the `Circle` class to implement the `Shape` interface and its `area()` method:

```java
class Circle implements Shape
{
    private final double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    @Override
    public double area() {
        return Math.PI * (this.radius * this.radius);
    }
}
```

Modify the `AreaCalculator` class so that it works with any type of `Shape`:

1. Change `List<Object>` to `List<Shape>`.
2. Update the constructor to accept a `List<Shape>`.
3. Update the `for` loop in the `sum()` method to iterate over `Shape` instances instead of `Object` instances.
4. Replace the `if`/`else` checks and individual area calls with a single statement, `total += shape.area()`. Through
dynamic dispatch, Java invokes the appropriate `area()` implementation at runtime.

```java
class AreaCalculator {
    private final List<Shape> shapes;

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

In the `main` method, change the type of `shapes` from `List<Object>` to `List<Shape>`:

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

Adding a new type of shape, such as `Rectangle`, now requires only a new class that implements the `Shape` interface and
its `area()` method. The `AreaCalculator` class no longer needs to be modified.

```java
class Rectangle implements Shape {
    private final double length;
    private final double width;

    public Rectangle(double length, double width) {
        this.length = length;
        this.width = width;
    }

    public double getLength() {
        return this.length;
    }

    public double getWidth() {
        return this.width;
    }

    @Override
    public double area() {
        return this.length * this.width;
    }
}
```

Then add `new Rectangle(10, 20)` to the list of shapes in the `main` method:

```java
public class OCPApplied {
    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Rectangle(10, 20), new Circle(2), 
                new Square(5), new Square(6));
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

```{mermaid}
:caption: OCP applied: extend by adding a Shape

classDiagram
    direction TB
    class Shape {
        <<interface>>
        +area() double
    }
    class AreaCalculator {
        -List~Shape~ shapes
        +sum() double
    }
    class Square {
        -double length
        +getLength() double
        +area() double
    }
    class Circle {
        -double radius
        +getRadius() double
        +area() double
    }
    class Rectangle {
        -double length
        -double width
        +getLength() double
        +getWidth() double
        +area() double
    }
    AreaCalculator o-- Shape : shapes
    Shape <|.. Square
    Shape <|.. Circle
    Shape <|.. Rectangle
```

## L - Liskov Substitution Principle

The **Liskov Substitution Principle (LSP)** states:
> Every subclass or derived class should be substitutable for its base or parent class without breaking the correctness of the program.

The `Shape` interface promises that every implementing class can return an area. Now suppose a `Line` class
implements `Shape`. A line has no area, so it cannot provide a meaningful implementation of the `area()` method. This violates the
Liskov Substitution Principle because a `Line` object cannot safely be used wherever a `Shape` is expected.

```java
class Line implements Shape {
    private final double length;

    public Line(double length) {
        this.length = length;
    }

    @Override
    public double area() {
        throw new UnsupportedOperationException("A line has no area");
    }
}
```

This code compiles, but `calculator.sum()` fails at runtime as soon as the list contains a `Line`. Therefore, `Line` is not a valid substitute for `Shape`.
Running the following `main` method with a `Line` object throws an exception:

```{mermaid}
:caption: LSP violated: Line cannot provide an area

classDiagram
    direction TB
    class Shape {
        <<interface>>
        +area() double
    }
    class AreaCalculator {
        -List~Shape~ shapes
        +sum() double
    }
    AreaCalculator o-- Shape : shapes
    Shape <|.. Rectangle
    Shape <|.. Circle
    Shape <|.. Square
    Shape <|.. Line
    class Line {
        -double length
        +area() double
    }
    note for Line "area() throws UnsupportedOperationException"
```

```java
public class LSPNotApplied {
    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Line(10), new Rectangle(10, 20), 
                new Circle(2), new Square(5), new Square(6));
        AreaCalculator calculator = new AreaCalculator(shapes);
        double sum = calculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(sum));
        System.out.println(output.html(sum));
    }
}
```

The program produces output similar to the following (line numbers depend on how the classes are laid out in your files):

```text
Exception in thread "main" java.lang.UnsupportedOperationException: A line has no area
	at com.dpp.solid.lsp.lsp_not_applied.Line.area(LSPNotApplied.java:19)
	at com.dpp.solid.lsp.lsp_not_applied.AreaCalculator.sum(LSPNotApplied.java:87)
	at com.dpp.solid.lsp.lsp_not_applied.LSPNotApplied.main(LSPNotApplied.java:113)
```

The solution is to stop promising an area where there is none: remove the `area()` method from `Shape` and declare it in a new interface, `ShapeWithArea`, which extends `Shape`:

```java
interface Shape {
}

interface ShapeWithArea extends Shape {
    double area();
}
```

`Shape` is now a marker interface that represents "any shape". It is deliberately empty in this example; in a real
application it would hold the members that truly apply to every shape, such as `String name()`.

Only shapes that have an area (`Rectangle`, `Circle`, and `Square`) implement `ShapeWithArea`, while `Line` implements only `Shape`.

```java
class Line implements Shape {
    private final double length;

    public Line(double length) {
        this.length = length;
    }
}

class Rectangle implements ShapeWithArea {
    private final double length;
    private final double width;

    public Rectangle(double length, double width) {
        this.length = length;
        this.width = width;
    }

    public double getLength() {
        return this.length;
    }

    public double getWidth() {
        return this.width;
    }

    @Override
    public double area() {
        return this.length * this.width;
    }
}

class Square implements ShapeWithArea
{
    private final double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    @Override
    public double area() {
        return this.length * this.length;
    }
}

class Circle implements ShapeWithArea
{
    private final double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    @Override
    public double area() {
        return Math.PI * (this.radius * this.radius);
    }
}
```

The `AreaCalculator` class accepts only a list of `ShapeWithArea` objects, which guarantees that every
shape in the list has an area and can safely be substituted wherever a `ShapeWithArea` is expected.

```java
class AreaCalculator {
    private final List<ShapeWithArea> shapes;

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

The `main` method now passes only shapes that have an area:

```java
public class LSPApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> shapes = List.of(new Rectangle(10, 20), new Circle(2), 
                new Square(5), new Square(6));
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

This design satisfies the Liskov Substitution Principle.

```{mermaid}
:caption: LSP applied: only ShapeWithArea promises an area

classDiagram
    direction TB
    class Shape {
        <<interface>>
    }
    class ShapeWithArea {
        <<interface>>
        +area() double
    }
    class AreaCalculator {
        -List~ShapeWithArea~ shapes
        +sum() double
    }
    Shape <|-- ShapeWithArea
    Shape <|.. Line
    ShapeWithArea <|.. Rectangle
    ShapeWithArea <|.. Circle
    ShapeWithArea <|.. Square
    AreaCalculator o-- ShapeWithArea : shapes
```

```{note}
Splitting an interface so that implementers are never forced to provide behavior they cannot honor is also the idea behind the next principle, the Interface Segregation Principle. Another classic LSP violation is a `Square` that extends a mutable `Rectangle` and breaks the expectation that width and height can be set independently.
```

## I - Interface Segregation Principle

The **Interface Segregation Principle (ISP)** states:
> A client should never be forced to implement an interface that it does not use, nor to depend on methods that it does not use.

This principle emphasizes that large, general-purpose interfaces should be divided into smaller, more specific ones, so that client classes need to know only about the methods relevant to them.

Consider a scenario in which the application must support two new three-dimensional shapes, `Cuboid` and `Sphere`, each of which needs to calculate both its surface area and its volume.

One approach is to merge everything into a single `Shape` interface that declares two methods, `area()` and `volume()`:

```java
interface Shape {
    double area();
    double volume();
}
```

This violates the Interface Segregation Principle: the `Square` and `Circle` classes have no volume, yet they are forced to implement a method that they do not use.

```{mermaid}
:caption: ISP violated: flat shapes are forced to implement volume()

classDiagram
    direction TB
    class Shape {
        <<interface>>
        +area() double
        +volume() double
    }
    class Square {
        -double length
        +area() double
        +volume() double
    }
    class Circle {
        -double radius
        +area() double
        +volume() double
    }
    Shape <|.. Square
    Shape <|.. Circle
    note for Square "volume() returns a meaningless 0"
    note for Circle "volume() returns a meaningless 0"
```

```java
class Square implements Shape {
    private final double length;

    public Square(double length)
    {
        this.length = length;
    }

    public double getLength() {
        return this.length;
    }

    @Override
    public double area() {
        return this.length * this.length;
    }

    @Override
    public double volume() {
        return 0;
    }
}

class Circle implements Shape {
    private final double radius;

    public Circle(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    @Override
    public double area() {
        return Math.PI * (this.radius * this.radius);
    }

    @Override
    public double volume() {
        return 0;
    }
}
```

Instead of relying on one large, monolithic interface, keep the granular interfaces from the previous section and add one more, so that each defines a specific capability:

```java
interface Shape {
}

interface ShapeWithArea extends Shape {
    double area();
}

interface ShapeWithVolume extends Shape {
    double volume();
}
```

Here, `Shape` is the base interface and can be implemented directly by shapes with neither area nor volume. `ShapeWithArea` is for shapes that have an area, and `ShapeWithVolume` is for shapes that have a volume.

The `Square` and `Circle` classes implement only `ShapeWithArea`, exactly as in the previous section.

The `Cuboid` and `Sphere` classes implement both `ShapeWithArea` and `ShapeWithVolume`. For a three-dimensional shape, `area()` returns the surface area:

```java
class Cuboid implements ShapeWithArea, ShapeWithVolume {
    private final double length;
    private final double width;
    private final double height;

    public Cuboid(double length, double width, double height) {
        this.length = length;
        this.width = width;
        this.height = height;
    }

    public double getLength() {
        return this.length;
    }

    public double getWidth() {
        return this.width;
    }

    public double getHeight() {
        return this.height;
    }

    @Override
    public double area() {
        return 2 * (length * width + width * height + height * length); // surface area
    }

    @Override
    public double volume() {
        return length * width * height;
    }
}

class Sphere implements ShapeWithArea, ShapeWithVolume {
    private final double radius;

    public Sphere(double radius)
    {
        this.radius = radius;
    }

    public double getRadius() {
        return this.radius;
    }

    @Override
    public double area() {
        return 4 * Math.PI * (this.radius * this.radius); // surface area
    }

    @Override
    public double volume() {
        return (4.0 / 3.0) * Math.PI * (this.radius * this.radius * this.radius);
    }
}
```

The `AreaCalculator` class from the previous section is unchanged. It accepts only a list of `ShapeWithArea` objects, which guarantees that every
shape in the list has an area. Its `sum()` method calculates their total area.

Similarly, a new `VolumeCalculator` class accepts only a list of `ShapeWithVolume` objects, which guarantees that every
shape in the list has a volume. Its `sum()` method calculates their total volume.

```{mermaid}
:caption: ISP applied: one small interface per capability

classDiagram
    direction TB
    class Shape {
        <<interface>>
    }
    class ShapeWithArea {
        <<interface>>
        +area() double
    }
    class ShapeWithVolume {
        <<interface>>
        +volume() double
    }
    class AreaCalculator {
        +sum() double
    }
    class VolumeCalculator {
        +sum() double
    }
    AreaCalculator o-- ShapeWithArea : shapes
    VolumeCalculator o-- ShapeWithVolume : shapes
    Shape <|-- ShapeWithArea
    Shape <|-- ShapeWithVolume
    ShapeWithArea <|.. Square
    ShapeWithArea <|.. Circle
    ShapeWithArea <|.. Cuboid
    ShapeWithArea <|.. Sphere
    ShapeWithVolume <|.. Cuboid
    ShapeWithVolume <|.. Sphere
```

```java
class VolumeCalculator {
    private final List<ShapeWithVolume> shapes;

    public VolumeCalculator(List<ShapeWithVolume> shapes) {
        this.shapes = shapes;
    }

    public double sum() {
        double total = 0;
        for (ShapeWithVolume shape : shapes) {
            total += shape.volume();
        }
        return total;
    }
}
```

Next, modify the `Outputter` class to accept both the area and volume totals and format them accordingly:

```java
class Outputter
{
    public String json(double areaSum, double volumeSum) {
        return "{\"areaSum\":" + areaSum + ",\"volumeSum\":" + volumeSum + "}";
    }

    public String html(double areaSum, double volumeSum) {
        return "<p>Sum of the areas of provided shapes: " + areaSum + "</p>\n"
                + "<p>Sum of the volumes of provided shapes: " + volumeSum + "</p>";
    }
}
```

The `main` method now creates one list of shapes with an area and another of shapes with a volume.
Because `Cuboid` and `Sphere` implement both interfaces, they can appear in both lists.
It uses the `AreaCalculator` and `VolumeCalculator` classes to calculate the total area and total volume,
respectively, and the updated `Outputter` class formats the results.

```java
public class ISPApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> aShapes = List.of(
                new Circle(2), new Square(5), new Square(6), 
                new Cuboid(2, 3, 4), new Sphere(5));
        List<ShapeWithVolume> vShapes = List.of(new Cuboid(2, 3, 4), 
                new Sphere(5));
        AreaCalculator areaCalculator = new AreaCalculator(aShapes);
        VolumeCalculator volumeCalculator = new VolumeCalculator(vShapes);
        double areaSum = areaCalculator.sum();
        double volumeSum = volumeCalculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(areaSum, volumeSum));
        System.out.println(output.html(areaSum, volumeSum));
    }
}
```

The program produces the following output:

```text
{"areaSum":439.7256359733385,"volumeSum":547.5987755982989}
<p>Sum of the areas of provided shapes: 439.7256359733385</p>
<p>Sum of the volumes of provided shapes: 547.5987755982989</p>
```

This approach ensures that clients are not forced to depend on interfaces, or methods within interfaces,
that they do not use, which leads to cleaner and more cohesive code.

## D - Dependency Inversion Principle

The **Dependency Inversion Principle (DIP)** states:
> Entities must depend on abstractions, not on concretions. The high-level module must not depend on the low-level module; both should depend on abstractions.

This principle promotes loose coupling.

Consider a high-level class that produces a report, `ReportGenerator`, which depends directly on three low-level classes: `AreaCalculator`, `VolumeCalculator`, and `Outputter`.

```{mermaid}
:caption: DIP violated: ReportGenerator depends on concrete classes

classDiagram
    direction TB
    class ReportGenerator {
        +generateHtml() String
    }
    class AreaCalculator {
        +sum() double
    }
    class VolumeCalculator {
        +sum() double
    }
    class Outputter {
        +json(double areaSum, double volumeSum) String
        +html(double areaSum, double volumeSum) String
    }
    ReportGenerator --> AreaCalculator
    ReportGenerator --> VolumeCalculator
    ReportGenerator --> Outputter
```

```java
class ReportGenerator {
    private final AreaCalculator areaCalculator;
    private final VolumeCalculator volumeCalculator;
    private final Outputter outputter;

    public ReportGenerator(AreaCalculator areaCalculator, 
                           VolumeCalculator volumeCalculator, Outputter outputter) {
        this.areaCalculator = areaCalculator;
        this.volumeCalculator = volumeCalculator;
        this.outputter = outputter;
    }

    public String generateHtml() {
        return outputter.html(areaCalculator.sum(), volumeCalculator.sum());
    }
}

public class DIPNotApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> aShapes = List.of(new Circle(2), 
                new Square(5), new Square(6));
        List<ShapeWithVolume> vShapes = List.of(new Cuboid(2, 3, 4), new Sphere(5));
        AreaCalculator areaCalculator = new AreaCalculator(aShapes);
        VolumeCalculator volumeCalculator = new VolumeCalculator(vShapes);
        ReportGenerator reportGenerator = new ReportGenerator(areaCalculator, 
                volumeCalculator, new Outputter());

        System.out.println(reportGenerator.generateHtml());
    }
}
```

This design uses the concrete `Outputter` class from the ISP section. Because `ReportGenerator` is tied to specific classes and to the `html()` method, switching to another format, such as JSON, requires modifying `ReportGenerator`.

The two-argument signature of `Outputter` is also a hidden dependency: it can only ever format exactly one area total and one volume total, and callers can easily swap the two arguments because both are plain `double` values. Adding a third metric would force changes to every class involved.

To fix this, we make the code depend on abstractions instead of concrete classes. Create two interfaces, `SumCalculator` and `Outputter`. `SumCalculator` declares `sum()`, and `Outputter` declares `format()`, which accepts a named set of results. The `Outputter` interface replaces the `Outputter` class from the previous sections, so remove that class.

```java
interface SumCalculator {
    double sum();
}

interface Outputter {
    String format(Map<String, Double> results);
}
```

Both calculators implement `SumCalculator`:

```java
class AreaCalculator implements SumCalculator {
    private final List<ShapeWithArea> shapes;

    public AreaCalculator(List<ShapeWithArea> shapes) {
        this.shapes = shapes;
    }

    @Override
    public double sum() {
        double total = 0;
        for (ShapeWithArea shape : shapes) {
            total += shape.area();
        }
        return total;
    }
}

class VolumeCalculator implements SumCalculator {
    private final List<ShapeWithVolume> shapes;

    public VolumeCalculator(List<ShapeWithVolume> shapes) {
        this.shapes = shapes;
    }

    @Override
    public double sum() {
        double total = 0;
        for (ShapeWithVolume shape : shapes) {
            total += shape.volume();
        }
        return total;
    }
}
```

Each output format has its own class that implements `Outputter`:

```java
class JsonOutputter implements Outputter {
    @Override
    public String format(Map<String, Double> results) {
        StringJoiner json = new StringJoiner(",", "{", "}");
        results.forEach((name, value) -> json.add("\"" + name + "\":" + value));
        return json.toString();
    }
}

class HtmlOutputter implements Outputter {
    @Override
    public String format(Map<String, Double> results) {
        StringJoiner html = new StringJoiner("\n");
        results.forEach((name, value) -> html.add("<p>" + name + ": " + value + "</p>"));
        return html.toString();
    }
}
```

The high-level `ReportGenerator` class now receives all of its dependencies through its constructor. It holds a named collection of calculators, so adding a new metric does not change this class. A `LinkedHashMap` keeps the report in a predictable order.

```java
class ReportGenerator {
    private final Map<String, SumCalculator> calculators;
    private final Outputter outputter;

    public ReportGenerator(Map<String, SumCalculator> calculators, Outputter outputter) {
        this.calculators = calculators;
        this.outputter = outputter;
    }

    public String generate() {
        Map<String, Double> results = new LinkedHashMap<>();
        calculators.forEach((name, calculator) -> results.put(name, calculator.sum()));
        return outputter.format(results);
    }
}
```

The `main` method registers one `AreaCalculator` for the shapes with an area and one `VolumeCalculator` for the shapes
with a volume under descriptive names. Each `Outputter` implementation then formats the results.

The `ReportGenerator` class now depends only on the abstractions `SumCalculator` and `Outputter` rather than on the concrete classes `AreaCalculator`, `VolumeCalculator`, and the old `Outputter`. This provides greater flexibility and easier maintenance, as new calculators or output formats can be added without modifying `ReportGenerator`.

```java
public class DIPApplied {
    public static void main(String[] args) {
        Map<String, SumCalculator> calculators = new LinkedHashMap<>();
        calculators.put("areaSum", new AreaCalculator(
                List.of(new Circle(2), new Square(5), new Square(6))));
        calculators.put("volumeSum", new VolumeCalculator(
                List.of(new Cuboid(2, 3, 4), new Sphere(5))));

        System.out.println(new ReportGenerator(calculators, 
            new JsonOutputter()).generate());
        System.out.println(new ReportGenerator(calculators, 
            new HtmlOutputter()).generate());
    }
}
```

The program produces the following output:

```text
{"areaSum":73.56637061435917,"volumeSum":547.5987755982989}
<p>areaSum: 73.56637061435917</p>
<p>volumeSum: 547.5987755982989</p>
```

`ReportGenerator` now works with any calculators or output format without modification. For example, to add XML support, you only need to write an `XmlOutputter` class:

```java
class XmlOutputter implements Outputter {
    @Override
    public String format(Map<String, Double> results) {
        StringJoiner xml = new StringJoiner("\n");
        xml.add("<?xml version=\"1.0\" encoding=\"UTF-8\"?>");
        xml.add("<result>");
        results.forEach((name, value) -> 
            xml.add("    <" + name + ">" + value + "</" + name + ">"));
        xml.add("</result>");
        return xml.toString();
    }
}
```

Then, use it in the `main` method:

```java
public class DIPApplied {
    public static void main(String[] args) {
        Map<String, SumCalculator> calculators = new LinkedHashMap<>();
        calculators.put("areaSum", new AreaCalculator(
                List.of(new Circle(2), new Square(5), new Square(6))));
        calculators.put("volumeSum", new VolumeCalculator(
                List.of(new Cuboid(2, 3, 4), new Sphere(5))));

        System.out.println(new ReportGenerator(calculators, 
            new JsonOutputter()).generate());
        System.out.println("\n" + new ReportGenerator(calculators, 
            new HtmlOutputter()).generate());
        System.out.println("\n" + new ReportGenerator(calculators, 
            new XmlOutputter()).generate());
    }
}
```

The program produces the following output:

```text
{"areaSum":73.56637061435917,"volumeSum":547.5987755982989}

<p>areaSum: 73.56637061435917</p>
<p>volumeSum: 547.5987755982989</p>

<?xml version="1.0" encoding="UTF-8"?>
<result>
    <areaSum>73.56637061435917</areaSum>
    <volumeSum>547.5987755982989</volumeSum>
</result>
```

This design makes the system more flexible and easier to test (for example, by injecting a mock `Outputter`), and it adheres to both the Dependency Inversion Principle and the Open-closed Principle.

```{mermaid}
:caption: DIP applied: both levels depend on abstractions

classDiagram
    direction TB
    class ReportGenerator {
        -Map~String, SumCalculator~ calculators
        -Outputter outputter
        +generate() String
    }
    class SumCalculator {
        <<interface>>
        +sum() double
    }
    class Outputter {
        <<interface>>
        +format(Map~String, Double~ results) String
    }
    ReportGenerator o-- SumCalculator : calculators
    ReportGenerator --> Outputter : outputter
    SumCalculator <|.. AreaCalculator
    SumCalculator <|.. VolumeCalculator
    Outputter <|.. JsonOutputter
    Outputter <|.. HtmlOutputter
    Outputter <|.. XmlOutputter
```