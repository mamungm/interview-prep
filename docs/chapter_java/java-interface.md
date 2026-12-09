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

# JAVA Interface

An `interface` in Java is a reference type that defines a contract containing methods and constants that 
implementing classes can use. It helps achieve `abstraction` and allows different classes to provide their 
own implementations of common behavior.

1. Defines common behavior without specifying its complete implementation.
2. Allows a class to implement multiple interfaces.

Consider a payment system that supports UPI and card payments. Both payment methods perform the same operation, 
but their implementations are different.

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

1. Payment declares the pay(int amount) method.
2. UPIPayment and CardPayment provide their own implementations.
3. The interface reference allows both objects to be accessed using the same type.

**Relationship Between Class and Interface**

Java supports the following relationships between classes and interfaces:

1. A class can extend only one class.
2. A class can implement multiple interfaces.
3. An interface can extend one or more interfaces.
4. An interface cannot implement a class or another interface.

**Use Cases of Class and Interface**

**Class**

1. Use a `class` to represent entities with properties and behaviors.
2. Use a `class` when objects need to maintain their own state.

**Interface**

1. Use an `interface` to define common behavior for unrelated classes.
2. Use an `interface` when multiple classes need to follow the same contract.

## Implementing an Interface

A class implements an interface using the `implements` keyword and provides implementations for its `abstract methods`.

```java
class ClassName implements InterfaceName1 {
    // Implement interface methods
}
```

The code above shows a class implementing a single interface.

## Multiple Inheritance Using Interfaces

Java does not support multiple inheritance through classes, but a class can implement multiple interfaces 
by separating their names with commas.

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

**Explanation:** UPIPayment `implements` both `Payment` and `Refundable` interfaces and provides 
implementations for their methods.

## Interface Features and Enhancements

Java 8 introduced default and static methods in interfaces. These features allow interfaces to provide 
method implementations in addition to abstract method declarations.

### Default Methods
A `default method` is a method declared using the default keyword that `contains an implementation`.

1. Can be `inherited` by implementing classes.
2. Can be `overridden` by implementing classes.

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

**Explanation:** The interface provides an implementation of `printReceipt(int amount)`. 
UPIPayment inherits and calls the method without overriding it.

### Static Methods
A `static method` belongs to the interface and is called using the interface name. It is not inherited by 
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
Is valid amount: true
```

**Explanation:** The `isValidAmount(int amount)` method is called directly using the interface name without 
creating an object.

### Functional Interfaces

A `functional interface` in Java is an interface with exactly **one** `abstract method`. It can be implemented 
using lambda expressions or method references, making it useful for functional programming.

1. Contain multiple default and static methods.
2. It can extend another interface if the resulting interface has only one abstract method.

**Rules of Functional Interfaces**

1. A functional interface must have exactly one abstract method, excluding methods matching public methods of Object.
2. It can contain multiple default and static methods.
3. It can inherit methods from other interfaces if they do not introduce additional independent abstract methods.
4. The @FunctionalInterface annotation enables compile-time validation but is not required.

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
Is valid amount: true
Paid 200 using Cash
```

**Explanation:**

`Payment` declares one abstract method `pay(int x)`. The lambda expression implements this method.

This was introduced in Java 8 to support functional programming. It allows you to create instances of 
functional interfaces using lambda expressions, making the code more concise and readable.

**Functional Interfaces Before Java 8**

Functional interfaces existed before Java 8. However, developers commonly used anonymous inner classes to 
implement them. Java 8 introduced lambda expressions and method references, providing shorter alternatives.
We can rewrite the lambda expression in the previous example using an anonymous inner class.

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

The anonymous class implements `pay(int amount)` explicitly. A lambda expression provides a shorter 
implementation for the same functional interface.

### Private Methods

1. Private methods can contain implementations.
2. They can be called only from other methods within the same interface.
3. They cannot be accessed or overridden by implementing classes.

```java
interface Payment {
    void pay(int amount);

    // Static method: a helper that belongs to Payment itself
    static boolean isValidAmount(int amount) {
        return amount > 0;
    }
    
    // Private instance method: shared by the default methods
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

The private `log(String message)` method is called internally by the default processWithFee(int amount) method. 
The implementing class can use `processWithFee(int amount)` but cannot directly access `log(String message)`. 
It can be instance or static method, but it cannot be called from outside the interface. The private static 
method `calculateFee(int amount)` is also used internally by the default method.

### Extending Interfaces

An interface can extend another interface using the `extends` keyword. The child interface inherits the abstract 
method declarations of its parent interface.

```java
interface Payment {
    void pay(int amount);
}

// Child interface: inherits pay() and process(), adds refund()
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

Interface `RefundablePayment` extends interface `Payment` and inherits its method declaration. 
Therefore, `UPIPayment` must implement both `pay(int amount)` and `refund(int amount)` 
but `CardPayment` only implements `pay(int amount)` since it does not implement `RefundablePayment`.

### Interfaces and Records with local interfaces

A `record` is a compact immutable class that can implement interfaces, and a local interface is 
declared inside a method body, so it's only visible there.

```java
interface Payment {
    void pay(int amount);
}

// Child interface: inherits pay() and process(), adds refund()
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

1. A `record` can implement interfaces but can't extend a class, because it already extends `java.lang.Record`. Its fields are implicitly `final`.
2. `equals()` compares field values, so new `UPIPayment("mamun@upi")` equals `p1`. A normal class would compare references.
3. A compact constructor (no parameter list) is the place for validation.
4. Local interfaces and local records are implicitly `static`. They can't capture local variables or this from the enclosing method, unlike anonymous classes and lambdas.
5. A local interface can't be public, private, or static, and it can't be used outside the method it's declared in.


### Sealed interface

A sealed interface (Java 17+) restricts which types may implement it. The `permits` clause lists the allowed subtypes, 
and each one must be declared `final`, `sealed`, or `non-sealed`.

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

**Exhaustive `switch` over sealed interfaces**

The Main class can use a `switch` statement to handle all known implementations of the sealed interface.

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
UPI account: mamun@upi
Card payment
PayPal account: mamun@mail.com
Crypto payment
```