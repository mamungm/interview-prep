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
            } else{
              throw new IllegalArgumentException("Unrecognized Type, not an instance of Square or Circle");  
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

As designed above, the `AreaCalculator` class violates the Single-responsibility Principle because it has two responsibilities:

1. **Calculation:** It calculates the areas of the shapes in its `sum()` method.
2. **Presentation:** It formats the result in its `output()` method. Supporting additional formats, such as HTML or JSON, would require modifying this class.

To apply SRP, move the presentation logic from the `output()` method into a separate class named `Outputter`:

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

The responsibilities are now divided between the two classes:
1. `AreaCalculator` calculates the sum of the areas.
2. `Outputter` formats the result for presentation.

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

    public double area(){
        return Math.pow(this.length, 2);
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

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }
}
```

The updated `AreaCalculator` class:

```java
class AreaCalculator {
    private final List<Object> shapes;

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
            } else{
              throw new IllegalArgumentException("Unrecognized Type, not an instance of Square or Circle");  
            }
        }
        return total;
    }
}
```

The remainder of the code is unchanged.

## O - Open-Closed Principle

The **Open-closed Principle (OCP)** states:
> Software entities should be open for extension but closed for modification.

In other words, it should be possible to extend the behavior of a class without modifying its existing source code.

Consider the `AreaCalculator` class from the previous section, after SRP has been applied, with particular attention to its `sum()` method:

```java
class AreaCalculator {
    private final List<Object> shapes;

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

Suppose a user wants to include additional shapes, such as triangles, pentagons, and hexagons, in the total. Each new shape would require editing this class and adding another `if`/`else` branch, which violates the Open-closed Principle.

Instead, the calculator should iterate over the shapes without using `if`/`else` statements to determine the type of each one.
A `Shape` interface makes this possible by allowing all shapes to be treated uniformly.

Define a `Shape` interface that declares an `area()` method:

```java
interface Shape{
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

    public double area(){
        return Math.pow(this.length, 2);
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

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }
}
```

Modify the `AreaCalculator` class so that it works with any type of `Shape`:
1. Change `List<Object>` to `List<Shape>`.
2. Update the second constructor to accept a `List<Shape>`.
3. Update the `for` loop in the `sum()` method to iterate over `Shape` instances instead of `Object` instances.
4. Replace the `if`/`else` checks and individual area calls with a single statement, `total += shape.area()`. Through
dynamic dispatch, Java invokes the appropriate `area()` implementation at runtime.

```java
class AreaCalculator {
    private final List<Shape> shapes;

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

    public double area(){
        return this.length * this.width;
    }
}
```

Then add `new Rectangle(10, 20)` to the list of shapes in the `main` method:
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

The program produces the following output:

```text
Exception in thread "main" java.lang.UnsupportedOperationException: A line has no area
	at com.dpp.solid.lsp.lsp_not_applied.Line.area(LSPNotApplied.java:19)
	at com.dpp.solid.lsp.lsp_not_applied.AreaCalculator.sum(LSPNotApplied.java:87)
	at com.dpp.solid.lsp.lsp_not_applied.LSPNotApplied.main(LSPNotApplied.java:113)
```

The solution is to remove the `area()` method from `Shape` and declare it in a new interface, `ShapeWithArea`, which extends `Shape`:
```java
interface Shape{
}

interface ShapeWithArea extends Shape{
    double area();
}
```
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

    public double area(){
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

    public double area(){
        return Math.pow(this.length, 2);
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

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }
}
```

The `AreaCalculator` class accepts only a list of `ShapeWithArea` objects, which guarantees that every
shape in the list has an area and can safely be substituted wherever a `ShapeWithArea` is expected.

```java
class AreaCalculator {
    private final List<ShapeWithArea> shapes;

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

The `main` method now passes only shapes that have an area:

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

This design satisfies the Liskov Substitution Principle.

## I - Interface Segregation Principle

The **Interface Segregation Principle (ISP)** states:
> A client should never be forced to implement an interface that it does not use, nor to depend on methods that it does not use.

This principle emphasizes that large, general-purpose interfaces should be divided into smaller, more specific ones, so that client classes need to know only about the methods relevant to them.

Consider a scenario in which the application must support two new three-dimensional shapes, `Cuboid` and `Sphere`, each of which needs to calculate both its surface area and its volume.

One approach is to update the `Shape` interface so that it declares two methods, `area()` and `volume()`:

```java
interface Shape {
    double area();
    double volume();
}
```

This violates the Interface Segregation Principle: the `Square` and `Circle` classes have no volume, yet they are forced to implement a method that they do not use.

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

    public double area(){
        return Math.pow(this.length, 2);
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

    public double area(){
        return Math.PI * Math.pow(this.radius, 2);
    }

    @Override
    public double volume() {
        return 0;
    }
}
```

Instead of relying on one large, monolithic interface, create separate, more granular interfaces that each define a specific capability:

```java
interface Shape{
}

interface ShapeWithArea extends Shape {
    double area();
}

interface ShapeWithVolume extends Shape {
    double volume();
}
```

Here, `Shape` is the base interface and can be implemented directly by shapes with neither area nor volume. `ShapeWithArea` is for shapes that have an area, and `ShapeWithVolume` is for shapes that have a volume.

The `Square` and `Circle` classes implement `ShapeWithArea`:
```java
class Square implements ShapeWithArea {
    private final double length;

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

class Circle implements ShapeWithArea {
    private final double radius;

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

The `Cuboid` and `Sphere` classes implement both `ShapeWithArea` and `ShapeWithVolume`:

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
        return 4 * Math.PI * Math.pow(this.radius, 2); // surface area
    }

    @Override
    public double volume() {
        return (4.0 / 3.0) * Math.PI * Math.pow(this.radius, 3);
    }
}
```
The `AreaCalculator` class accepts only a list of `ShapeWithArea` objects, which guarantees that every
shape in the list has an area. Its `sum()` method calculates their total area.

```java
class AreaCalculator {
    private final List<ShapeWithArea> shapes;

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

Similarly, a new `VolumeCalculator` class accepts only a list of `ShapeWithVolume` objects, which guarantees that every
shape in the list has a volume. Its `sum()` method calculates their total volume.

```java
class VolumeCalculator {
    private final List<ShapeWithVolume> shapes;

    public VolumeCalculator() {
        this(new ArrayList<>());
    }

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
    public String json(double aValue, double vValue) {
        return "{\"area sum\":" + aValue + ",\"volume sum\":" + vValue + "}";
    }

    public String html(double aValue, double vValue) {
        return String.join("",
                "<p>",
                "Sum of the areas of provided shapes: ",
                String.valueOf(aValue),
                "</p>\n",
                "<p>",
                "Sum of the volumes of provided shapes: ",
                String.valueOf(vValue),
                "</p>"
        );
    }
}
```

The `main` method now creates one list of shapes with an area and another of shapes with a volume.
It uses the `AreaCalculator` and `VolumeCalculator` classes to calculate the total area and total volume,
respectively, and the updated `Outputter` class formats the results.

```java
public class ISPApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> aShapes = List.of(new Circle(2), new Square(5), new Square(6));
        List<ShapeWithVolume> vShapes = List.of(new Cuboid(2, 3, 4), new Sphere(5));
        AreaCalculator aCalculator = new AreaCalculator(aShapes);
        VolumeCalculator vCalculator = new VolumeCalculator(vShapes);
        double aSum = aCalculator.sum();
        double vSum = vCalculator.sum();
        Outputter output = new Outputter();

        System.out.println(output.json(aSum, vSum));
        System.out.println(output.html(aSum, vSum));
    }
}
```

This approach ensures that clients are not forced to depend on interfaces, or methods within interfaces,
that they do not use, which leads to cleaner and more cohesive code.

## D - Dependency Inversion Principle

The **Dependency Inversion Principle (DIP)** states:
> Entities must depend on abstractions, not on concretions. The high-level module must not depend on the low-level module; both should depend on abstractions.

This principle promotes loose coupling.

Consider a high-level class that produces a report, `ReportGenerator`, which depends directly on three low-level classes: `AreaCalculator`, `VolumeCalculator`, and `Outputter`.

```java
class ReportGenerator {
    private final AreaCalculator aCalculator;
    private final VolumeCalculator vCalculator;
    private final Outputter outputter;

    public ReportGenerator(AreaCalculator aCalculator, VolumeCalculator vCalculator, Outputter outputter) {
        this.aCalculator = aCalculator;
        this.vCalculator = vCalculator;
        this.outputter = outputter;
    }

    public String generateHtml() {
        return outputter.html(aCalculator.sum(), vCalculator.sum());
    }
}

public class DIPNotApplied {
    public static void main(String[] args) {
        List<ShapeWithArea> aShapes = List.of(new Circle(2), new Square(5), new Square(6));
        List<ShapeWithVolume> vShapes = List.of(new Cuboid(2, 3, 4), new Sphere(5));
        AreaCalculator aCalculator = new AreaCalculator(aShapes);
        VolumeCalculator vCalculator = new VolumeCalculator(vShapes);
        ReportGenerator reportGenerator = new ReportGenerator(aCalculator, vCalculator, new Outputter());

        System.out.println(reportGenerator.generateHtml());
    }
}
```

This design uses the concrete `Outputter` class from the ISP section. Because `ReportGenerator` is tied to specific classes and to the `html()` method, switching to another format, such as JSON, requires modifying `ReportGenerator`.

To fix this, we make the code depend on abstractions instead of concrete classes. Create two interfaces, `SumCalculator` and `Outputter`, which declare the `sum()` and `format()` methods, respectively:

```java
interface SumCalculator {
    double sum();
}

interface Outputter {
    String format(double aValue, double vValue);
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
    public String format(double aValue, double vValue) {
        return "{\"area sum\":" + aValue + ",\"volume sum\":" + vValue + "}";
    }
}

class HtmlOutputter implements Outputter {
    @Override
    public String format(double aValue, double vValue) {
        return String.join("",
                "<p>",
                "Sum of the areas of provided shapes: ",
                String.valueOf(aValue),
                "</p>\n",
                "<p>",
                "Sum of the volumes of provided shapes: ",
                String.valueOf(vValue),
                "</p>"
        );
    }
}
```

The high-level `ReportGenerator` class now receives all of its dependencies through its constructor:

```java
class ReportGenerator {
    private final SumCalculator aCalculator;
    private final SumCalculator vCalculator;
    private final Outputter outputter;

    public ReportGenerator(SumCalculator aCalculator, SumCalculator vCalculator, Outputter outputter) {
        this.aCalculator = aCalculator;
        this.vCalculator = vCalculator;
        this.outputter = outputter;
    }

    public String generate() {
        return outputter.format(aCalculator.sum(), vCalculator.sum());
    }
}
```

The `main` method creates one `AreaCalculator` for the shapes with an area and one `VolumeCalculator` for the shapes
with a volume. They calculate the total area and total volume, respectively, and each `Outputter` implementation
formats the results.

The `ReportGenerator` class now depends on the abstractions `SumCalculator` and `Outputter` rather than on the concrete classes `AreaCalculator`, `VolumeCalculator`, and `Outputter`. This provides greater flexibility and easier maintenance, as new calculators or output formats can be added without modifying `ReportGenerator`.

```java
public class DIPApplied {
    public static void main(String[] args) {
        SumCalculator areas = new AreaCalculator(
                List.of(new Circle(2), new Square(5), new Square(6)));
        SumCalculator volumes = new VolumeCalculator(
                List.of(new Cuboid(2, 3, 4), new Sphere(5)));

        System.out.println(new ReportGenerator(areas, volumes, new JsonOutputter()).generate());
        System.out.println(new ReportGenerator(areas, volumes, new HtmlOutputter()).generate());
    }
}
```

The program produces the following output:

```text
{"area sum":73.56637061435917,"volume sum":547.5987755982989}
<p>Sum of the areas of provided shapes: 73.56637061435917</p>
<p>Sum of the volumes of provided shapes: 547.5987755982989</p>
```

`ReportGenerator` now works with any calculator or output format without modification. For example, to add XML support, you only need to write an `XMLOutputter` class:

```java
class XMLOutputter implements Outputter {
    @Override
    public String format(double aValue, double vValue) {
        return String.join("\n",
                "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
                "<result>",
                "    <areaSum>" + aValue + "</areaSum>",
                "    <volumeSum>" + vValue + "</volumeSum>",
                "</result>"
        );
    }
}
```

Then, use it in the `main` method:

```java
public class DIPApplied {
    public static void main(String[] args) {
        SumCalculator areas = new AreaCalculator(
                List.of(new Circle(2), new Square(5), new Square(6)));
        SumCalculator volumes = new VolumeCalculator(
                List.of(new Cuboid(2, 3, 4), new Sphere(5)));

        System.out.println(new ReportGenerator(areas, volumes, new JsonOutputter()).generate());
        System.out.println("\n" + new ReportGenerator(areas, volumes, new HtmlOutputter()).generate());
        System.out.println("\n" + new ReportGenerator(areas, volumes, new XMLOutputter()).generate());
    }
}
```

The program produces the following output:

```text
{"area sum":73.56637061435917,"volume sum":547.5987755982989}

<p>Sum of the areas of provided shapes: 73.56637061435917</p>
<p>Sum of the volumes of provided shapes: 547.5987755982989</p>

<?xml version="1.0" encoding="UTF-8"?>
<result>
    <areaSum>73.56637061435917</areaSum>
    <volumeSum>547.5987755982989</volumeSum>
</result>
```

This design makes the system more flexible and easier to test (for example, by injecting a mock `Outputter`), and it adheres to both the Dependency Inversion Principle and the Open-closed Principle.