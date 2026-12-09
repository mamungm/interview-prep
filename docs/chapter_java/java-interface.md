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

# Java Interfaces

An `interface` in Java is a reference type that defines a contract consisting of method declarations and constants.
Implementing classes must adhere to this contract. Interfaces support `abstraction` and allow unrelated classes to
provide their own implementations of common behavior.

Key characteristics:

1. An interface defines common behavior without dictating how it is implemented.
2. A class can implement multiple interfaces.

Consider a payment system that supports both UPI and card payments. Each method performs the same operation
(making a payment), but the implementation differs.

```java
interface Payment{
    void pay(int amount);
}

// UPI payment implementation
class UPIPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        Payment p1 = new UPIPayment();
        p1.pay(500);
        
        Payment p2 = new CardPayment();
        p2.pay(1000);
    }
}
```

```text
Paid 500 using UPI
Paid 1000 using Card
```

**Explanation:**

1. The `Payment` interface declares the `pay(int amount)` method.
2. `UPIPayment` and `CardPayment` each provide their own implementation of that method.
3. Because both classes implement `Payment`, objects of either type can be referenced through the same interface type.

**Relationships Between Classes and Interfaces**

Java supports the following relationships between classes and interfaces:

1. A class can extend only one class.
2. A class can implement multiple interfaces.
3. An interface can extend one or more interfaces.
4. An interface cannot implement a class or another interface.

**When to Use a Class vs. an Interface**

**Class**

1. Use a `class` to represent entities that have both properties and behavior.
2. Use a `class` when objects need to maintain their own state.

**Interface**

1. Use an `interface` to define common behavior for otherwise unrelated classes.
2. Use an `interface` when multiple classes must follow the same contract.

## Implementing an Interface

A class implements an interface using the `implements` keyword and must provide an implementation for each of the
interface's `abstract methods`.

```java
class ClassName implements InterfaceName1 {
    // Implement interface methods
}
```

The code above shows a class implementing a single interface.

## Multiple Inheritance Using Interfaces

Java does not support multiple inheritance of classes. However, a class can implement multiple interfaces by listing
them after the `implements` keyword, separated by commas.

```java
interface Payment{
    void pay(int amount);
}

interface Refundable {
    void refund(int amount);
}

// UPI payment implementation
class UPIPayment implements Payment, Refundable{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
    
    @Override
    public void refund(int amount) {
        System.out.println("Refunded " + amount + " to UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        Payment p1 = new UPIPayment();
        p1.pay(500);
        
        Refundable r1 = (Refundable) p1; // Casting to Refundable interface
        r1.refund(250);
        
        Payment p2 = new CardPayment();
        p2.pay(1000);
    }
}
```

```text
Paid 500 using UPI
Refunded 250 to UPI
Paid 1000 using Card
```

**Explanation:** `UPIPayment` implements both the `Payment` and `Refundable` interfaces and provides an implementation
for the methods declared in each.

## Interface Features and Enhancements

Java 8 introduced default and static methods in interfaces. These features allow an interface to provide method
implementations in addition to abstract method declarations.

### Default Methods

A `default method` is declared with the `default` keyword and `contains an implementation`.

1. It is `inherited` by implementing classes.
2. It can be `overridden` by implementing classes.

```java
interface Payment{
    void pay(int amount);
    
    // Default method: every payment type inherits this
    default void printReceipt(int amount) {
        System.out.println("Receipt: payment of " + amount);
    }
}

// UPI payment implementation
class UPIPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        Payment p1 = new UPIPayment();
        p1.pay(500);
        p1.printReceipt(500);
        
        Payment p2 = new CardPayment();
        p2.pay(1000);
        p2.printReceipt(1000);
    }
}
```

```text
Paid 500 using UPI
Receipt: payment of 500
Paid 1000 using Card
Receipt: payment of 1000
```

**Explanation:** The interface supplies an implementation of `printReceipt(int amount)`. Both `UPIPayment` and
`CardPayment` inherit the method and call it without overriding it.

### Static Methods

A `static method` belongs to the interface itself and is invoked using the interface name. It is not inherited by
implementing classes.

```java
interface Payment{
    void pay(int amount);
    
    // Static method: a helper that belongs to Payment itself
    static boolean isValidAmount(int amount) {
        return amount > 0;
    }
}

// UPI payment implementation
class UPIPayment implements Payment {
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        Payment p1 = new UPIPayment();
        p1.pay(500);
        
        boolean isValid = Payment.isValidAmount(500); // Calling static method
        System.out.println("Is valid amount: " + isValid);
        
        Payment p2 = new CardPayment();
        p2.pay(1000);
    }
}
```

```text
Paid 500 using UPI
Is valid amount: true
Paid 1000 using Card
```

**Explanation:** The `isValidAmount(int amount)` method is called directly on the interface name, without creating an
object.

### Functional Interfaces

A `functional interface` is an interface with exactly **one** `abstract method`. It can be implemented using lambda
expressions or method references, which makes it a cornerstone of functional programming in Java.

1. A functional interface can contain any number of default and static methods.
2. It can extend another interface, provided the resulting interface still has only one abstract method.

**Rules for Functional Interfaces**

1. A functional interface must have exactly one abstract method, not counting methods that match public methods of `Object`.
2. It can contain multiple default and static methods.
3. It can inherit methods from other interfaces, provided they do not introduce additional abstract methods.
4. The `@FunctionalInterface` annotation enables compile-time validation but is not required.

```java
@FunctionalInterface
interface Payment {
    void pay(int amount);

    // Static method: a helper that belongs to Payment itself
    static boolean isValidAmount(int amount) {
        return amount > 0;
    }
}

// UPI payment implementation
class UPIPayment implements Payment {
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        Payment p1 = new UPIPayment();
        p1.pay(500);

        boolean isValid = Payment.isValidAmount(500); // Calling static method
        System.out.println("Is valid amount: " + isValid);

        Payment p2 = new CardPayment();
        p2.pay(1000);

        // Lambda: a new payment type without writing a class
        Payment p3 = amount -> System.out.println("Paid " + amount + " using Cash");
        p3.pay(200);
    }
}
```

```text
Paid 500 using UPI
Is valid amount: true
Paid 1000 using Card
Paid 200 using Cash
```

**Explanation:**

`Payment` declares a single abstract method, `pay(int amount)`, and the lambda expression provides its implementation.

Lambda expressions were introduced in Java 8 to support functional programming. They allow you to create instances of
functional interfaces concisely, resulting in code that is shorter and easier to read.

**Functional Interfaces Before Java 8**

Functional interfaces existed before Java 8, but developers typically implemented them using anonymous inner classes.
Java 8 introduced lambda expressions and method references as more concise alternatives. The lambda expression in the
previous example can be rewritten as an anonymous inner class, as shown below.

```java
// Anonymous inner class: a one-off implementation without a class name
Payment p3 = new Payment() {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using Cash");
    }
};
p3.pay(200);
```

The anonymous class implements `pay(int amount)` explicitly, whereas a lambda expression provides the same
implementation in a more compact form.

### Private Methods

Private methods (Java 9+) allow an interface to share code between its default and static methods without exposing
that code to implementing classes.

1. Private methods contain implementations.
2. They can be called only from other methods within the same interface.
3. They cannot be accessed or overridden by implementing classes.

```java
interface Payment {
    void pay(int amount);

    // Static method: a helper that belongs to Payment itself
    static boolean isValidAmount(int amount) {
        return amount > 0;
    }
    
    // Private instance method: used by the default method below
    private void log(String message) {
        System.out.println("[LOG] " + message);
    }

    // Private static method: shared logic, callable from static or default methods
    private static int calculateFee(int amount) {
        return amount / 100; // 1% fee
    }
    
    default void processWithFee(int amount) {
        int total = amount + calculateFee(amount);
        log("Processing " + amount + " with fee, total " + total);
        pay(total);
    }
}

// UPI payment implementation
class UPIPayment implements Payment {
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        // Using default method with fee
        Payment p1 = new UPIPayment();
        p1.processWithFee(500);
        p1.processWithFee(-100); // Invalid amount, but still processed with fee

        Payment p2 = new CardPayment();
        p2.pay(1000);

        p2.processWithFee(1000);
        p2.processWithFee(-100); // Invalid amount, but still processed with fee

        // p1.log("test");           // compile error: log() is private
        // Payment.calculateFee(10); // compile error: calculateFee() is private
    }
}
```

```text
[LOG] Processing 500 with fee, total 505
Paid 505 using UPI
[LOG] Processing -100 with fee, total -101
Paid -101 using UPI
Paid 1000 using Card
[LOG] Processing 1000 with fee, total 1010
Paid 1010 using Card
[LOG] Processing -100 with fee, total -101
Paid -101 using Card
```

**Explanation:**

The private `log(String message)` method is called internally by the default method `processWithFee(int amount)`.
Implementing classes can call `processWithFee(int amount)` but cannot access `log(String message)` directly.
A private method may be either an instance method or a static method, but in both cases it is accessible only from
within the interface. The private static method `calculateFee(int amount)` is likewise used internally by the default
method.

### Extending Interfaces

An interface can extend another interface using the `extends` keyword. The child interface inherits the abstract
method declarations of its parent.

```java
interface Payment {
    void pay(int amount);
}

// Child interface: inherits pay(), adds refund()
interface RefundablePayment extends Payment {
    void refund(int amount);
}

// UPI payment implementation
class UPIPayment implements RefundablePayment {
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using UPI");
    }

    @Override
    public void refund(int amount) {
        System.out.println("Refunded " + amount + " using UPI");
    }
}

// Card payment implementation
class CardPayment implements Payment{
    @Override
    public void pay(int amount){
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args){
        RefundablePayment p1 = new UPIPayment();
        p1.pay(500);
        p1.refund(250);

        Payment p2 = new CardPayment();
        p2.pay(1000);
    }
}
```

```text
Paid 500 using UPI
Refunded 250 using UPI
Paid 1000 using Card
```

**Explanation:**

The `RefundablePayment` interface extends `Payment` and inherits its method declaration. Consequently, `UPIPayment`
must implement both `pay(int amount)` and `refund(int amount)`, whereas `CardPayment` implements only
`pay(int amount)` because it does not implement `RefundablePayment`.

### Interfaces, Records, and Local Interfaces

A `record` is a compact, immutable class that can implement interfaces. A local interface is declared inside a method
body and is visible only within that method.

```java
interface Payment {
    void pay(int amount);
}

// Child interface: inherits pay(), adds refund()
interface RefundablePayment extends Payment {
    void refund(int amount);
}

// Records implementing interfaces: fields become final, accessors are generated
record UPIPayment(String upiId) implements RefundablePayment {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using UPI (" + upiId + ")");
    }

    @Override
    public void refund(int amount) {
        System.out.println("Refunded " + amount + " to UPI (" + upiId + ")");
    }
}

record CardPayment(String cardNumber, String holder) implements Payment {
    // Compact constructor: validation runs before fields are assigned
    CardPayment {
        if (cardNumber.length() < 4) {
            throw new IllegalArgumentException("Invalid card number");
        }
    }

    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using Card of " + holder);
    }
}

public class Main {
    public static void main(String[] args) {
        RefundablePayment p1 = new UPIPayment("mamun@upi");
        p1.pay(500);
        p1.refund(250);

        Payment p2 = new CardPayment("1234567890", "Mamun");
        p2.pay(1000);

        // Records give you toString(), equals() and hashCode() for free
        System.out.println(p1);
        System.out.println(p1.equals(new UPIPayment("mamun@upi")));

        // Local interface: declared inside a method, visible only here
        interface Receipt {
            String generate(int amount);
        }

        // Local record implementing the local interface
        record SimpleReceipt(String merchant) implements Receipt {
            @Override
            public String generate(int amount) {
                return "Receipt from " + merchant + ": " + amount;
            }
        }

        Receipt receipt = new SimpleReceipt("Dollarama");
        System.out.println(receipt.generate(500));

        // A lambda also works, since Receipt has one abstract method
        Receipt shortReceipt = amount -> "Paid " + amount;
        System.out.println(shortReceipt.generate(200));
    }
}
```

```text
Paid 500 using UPI (mamun@upi)
Refunded 250 to UPI (mamun@upi)
Paid 1000 using Card of Mamun
UPIPayment[upiId=mamun@upi]
true
Receipt from Dollarama: 500
Paid 200
```

**Explanation:**

1. A `record` can implement interfaces but cannot extend a class, because it implicitly extends `java.lang.Record`. Its fields are implicitly `final`.
2. `equals()` compares field values, so `new UPIPayment("mamun@upi")` is equal to `p1`. A regular class would compare object references instead.
3. A compact constructor (one without a parameter list) is the appropriate place for validation logic.
4. Local interfaces and local records are implicitly `static`. Unlike anonymous classes and lambdas, they cannot capture local variables or `this` from the enclosing method.
5. A local interface cannot be declared `public`, `private`, or `static`, and it cannot be used outside the method in which it is declared.

### Sealed Interfaces

A sealed interface (Java 17+) restricts which types may implement it. The `permits` clause lists the allowed
subtypes, and each permitted subtype must be declared `final`, `sealed`, or `non-sealed`.

```java
// Only these three types may implement Payment
sealed interface Payment permits UPIPayment, CardPayment, WalletPayment {
    void pay(int amount);

    static boolean isValidAmount(int amount) {
        return amount > 0;
    }

    default void process(int amount) {
        if (isValidAmount(amount)) {
            pay(amount);
        } else {
            System.out.println("Rejected invalid amount: " + amount);
        }
    }
}

// Records are implicitly final, so they satisfy the rule
record UPIPayment(String upiId) implements Payment {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using UPI (" + upiId + ")");
    }
}

// final class: no further subclasses
final class CardPayment implements Payment {
    private final String holder;

    CardPayment(String holder) {
        this.holder = holder;
    }

    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using Card of " + holder);
    }
}

// sealed sub-interface: restricts its own implementers further
sealed interface WalletPayment extends Payment permits PayPalPayment, CryptoPayment {
}

record PayPalPayment(String email) implements WalletPayment {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using PayPal (" + email + ")");
    }
}

// non-sealed: opens this branch, anyone may extend it
non-sealed class CryptoPayment implements WalletPayment {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using Crypto");
    }
}

public class Main {
    public static void main(String[] args) {
        Payment p1 = new UPIPayment("mamun@upi");
        Payment p2 = new CardPayment("Mamun");
        Payment p3 = new PayPalPayment("mamun@mail.com");
        Payment p4 = new CryptoPayment();

        p1.process(500);
        p2.process(1000);
        p3.process(200);
        p4.process(-5);

        // Payment p5 = new Payment() { ... };  // compile error: not permitted
    }
}
```

```text
Paid 500 using UPI (mamun@upi)
Paid 1000 using Card of Mamun
Paid 200 using PayPal (mamun@mail.com)
Rejected invalid amount: -5
```

**Exhaustive `switch` over Sealed Interfaces**

Because the set of permitted implementations is known at compile time, a `switch` over a sealed interface can cover
every case without a `default` branch. The compiler verifies that the switch is exhaustive. Pattern matching for `switch` requires Java 21+.

```java
public class Main {
    // Switch over a sealed type: no default needed, compiler checks all cases
    static String describe(Payment payment) {
        return switch (payment) {
            case UPIPayment u -> "UPI account " + u.upiId();
            case CardPayment c -> "Card payment";
            case PayPalPayment p -> "PayPal account " + p.email();
            case CryptoPayment c -> "Crypto payment";
        };
    }
    
    public static void main(String[] args) {
        Payment p1 = new UPIPayment("mamun@upi");
        Payment p2 = new CardPayment("Mamun");
        Payment p3 = new PayPalPayment("mamun@mail.com");
        Payment p4 = new CryptoPayment();

        System.out.println(describe(p1));
        System.out.println(describe(p2));
        System.out.println(describe(p3));
        System.out.println(describe(p4));
    }
}
```

```text
UPI account mamun@upi
Card payment
PayPal account mamun@mail.com
Crypto payment
```
