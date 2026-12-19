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

# Java Exceptions

An `exception` is an object that represents a problem which interrupts the normal flow of a program. When a method
throws an exception, Java searches back through the `call stack` for code that can handle it. If none is found, the
thread terminates and the stack trace is printed.

Key characteristics:

1. Every exception is a subclass of `Throwable`.
2. Exceptions separate error-handling code from normal business logic.

Consider a payment system that rejects invalid amounts. The payment method throws an exception, and the caller decides
how to respond.

```java
public class Main{
    static void pay(int amount){
        if (amount <= 0) {
            throw new IllegalArgumentException("Invalid amount: " + amount);
        }
        System.out.println("Paid " + amount);
    }

    public static void main(String[] args){
        try {
            pay(500);
            pay(-100);
            pay(1000); // skipped: the line above threw
        } catch (IllegalArgumentException e) {
            System.out.println("Payment failed. " + e.getMessage());
        }
    }
}
```

```text
Paid 500
Payment failed. Invalid amount: -100
```

**Explanation:**

1. `pay(int amount)` throws an `IllegalArgumentException` when the amount is not positive.
2. The remaining statements in the `try` block are skipped.
3. The matching `catch` block handles the exception, and the program continues normally.

**The Exception Hierarchy**

1. `Throwable` is the root class.
2. `Error` represents serious JVM problems, such as `OutOfMemoryError`. Applications normally do not catch it.
3. `Exception` represents conditions that an application may want to handle.
4. `RuntimeException` is a subclass of `Exception` that usually indicates a programming mistake.

## Checked vs Unchecked Exceptions

Java divides exceptions into two groups based on whether the compiler forces you to deal with them.

**Checked**

1. Includes `Exception` and its subclasses, except `RuntimeException` and its subclasses.
2. Must be caught or declared with `throws`.
3. Use it for recoverable problems outside the program's control, such as a missing file or a network failure.

**Unchecked**

1. Includes `RuntimeException`, `Error` and their subclasses.
2. Does not need to be caught or declared.
3. Typically signals a bug, such as `NullPointerException` or `ArrayIndexOutOfBoundsException`.

### Checked Exceptions

A `checked exception` is verified at compile time.

```java
class PaymentDeclinedException extends Exception {
    PaymentDeclinedException(String message) {
        super(message);
    }
}

public class Main{
    static void pay(int amount) throws PaymentDeclinedException {
        if (amount > 5000) {
            throw new PaymentDeclinedException("Limit exceeded for " + amount);
        }
        System.out.println("Paid " + amount);
    }

    public static void main(String[] args){
        try {
            pay(500);
            pay(9000);
        } catch (PaymentDeclinedException e) {
            System.out.println("Declined: " + e.getMessage());
        }
    }
}
```

```text
Paid 500
Declined: Limit exceeded for 9000
```

**Explanation:** `PaymentDeclinedException` extends `Exception`, so it is checked. Removing the `try`-`catch` block
from `main` causes a compile error, unless `main` declares `throws PaymentDeclinedException`.

### Unchecked Exceptions

An `unchecked exception` is not verified at compile time.

```java
public class Main{
    public static void main(String[] args){
        String[] methods = {"UPI", "Card"};

        try {
            System.out.println(methods[2]);
        } catch (ArrayIndexOutOfBoundsException e) {
            System.out.println("Caught: " + e.getClass().getSimpleName());
        }

        // Better: prevent the exception instead of catching it
        int index = 2;
        if (index < methods.length) {
            System.out.println(methods[index]);
        } else {
            System.out.println("No payment method at index " + index);
        }
    }
}
```

```text
Caught: ArrayIndexOutOfBoundsException
No payment method at index 2
```

**Explanation:** The compiler accepts the array access without any handling code. Since the problem is a programming
mistake, checking the index is preferable to catching the exception.

## Handling Exceptions

| Keyword | Purpose |
|---------|---------|
| `try` | Encloses code that may throw |
| `catch` | Handles a matching exception type |
| `finally` | Runs whether or not an exception occurred |
| `throw` | Throws an exception object |
| `throws` | Declares the exceptions a method may pass to its caller |

### The finally Block

A `finally` block is used for code that must run in every case.

```java
public class Main{
    static void pay(int amount){
        try {
            if (amount <= 0) {
                throw new IllegalArgumentException("Invalid amount");
            }
            System.out.println("Paid " + amount);
        } catch (IllegalArgumentException e) {
            System.out.println("Error: " + e.getMessage());
        } finally {
            System.out.println("Transaction logged for " + amount);
        }
    }

    public static void main(String[] args){
        pay(500);
        pay(0);
    }
}
```

```text
Paid 500
Transaction logged for 500
Error: Invalid amount
Transaction logged for 0
```

**Explanation:**

1. The `finally` block runs after both the successful and the failed payment.
2. It does not run if the JVM stops first, for example through `System.exit()`.
3. Avoid `return` inside `finally`, because it discards any pending exception.

### Multi-catch

Java 7 introduced `multi-catch`, which handles several unrelated exception types in one block.

```java
public class Main{
    static void pay(String input){
        try {
            int amount = Integer.parseInt(input.trim());
            System.out.println("Paid " + amount);
        } catch (NumberFormatException | NullPointerException e) {
            System.out.println("Bad input: " + input);
        }
    }

    public static void main(String[] args){
        pay("500");
        pay("five hundred");
        pay(null);
    }
}
```

```text
Paid 500
Bad input: five hundred
Bad input: null
```

**Explanation:**

1. One `catch` block handles both types, which removes duplicate code.
2. The listed types cannot be parent and child of each other.
3. When using separate `catch` blocks, place the subclass before the superclass.

The `NullPointerException` is caught here only to show the syntax. In production code, check for `null` instead.

### Exception Chaining

`Exception chaining` wraps a low-level exception in a more meaningful one while keeping the original as the `cause`.

```java
class PaymentException extends RuntimeException {
    PaymentException(String message, Throwable cause) {
        super(message, cause);
    }
}

public class Main{
    static void pay(String input){
        try {
            System.out.println("Paid " + Integer.parseInt(input));
        } catch (NumberFormatException e) {
            throw new PaymentException("Payment failed", e);
        }
    }

    public static void main(String[] args){
        try {
            pay("abc");
        } catch (PaymentException e) {
            System.out.println(e.getMessage());
            System.out.println("Cause: " + e.getCause().getClass().getSimpleName());
        }
    }
}
```

```text
Payment failed
Cause: NumberFormatException
```

**Explanation:** The caller sees a payment-level error, and `getCause()` still returns the original exception for
debugging.

### Exceptions and Method Overriding

An overriding method cannot declare new or broader checked exceptions than the method it overrides.

```java
import java.io.FileNotFoundException;
import java.io.IOException;

interface Payment {
    void pay(int amount) throws IOException;
}

// Allowed: narrower checked exception
class UPIPayment implements Payment {
    @Override
    public void pay(int amount) throws FileNotFoundException {
        System.out.println("Paid " + amount + " using UPI");
    }
}

// Allowed: no exception at all
class CardPayment implements Payment {
    @Override
    public void pay(int amount) {
        System.out.println("Paid " + amount + " using Card");
    }
}

public class Main{
    public static void main(String[] args) throws IOException {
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

**Explanation:** `FileNotFoundException` is a subclass of `IOException`, so `UPIPayment` may declare it. Declaring
`throws Exception` in either class would not compile.

## try-with-resources

The `try-with-resources` statement (Java 7+) closes resources automatically. A resource is any object whose class
implements `AutoCloseable`.

```java
try (ResourceType name = new ResourceType()) {
    // Use the resource
}
```

### Automatic Closing

```java
class PaymentSession implements AutoCloseable {
    PaymentSession() {
        System.out.println("Session opened");
    }

    void pay(int amount) {
        System.out.println("Paid " + amount);
    }

    @Override
    public void close() {
        System.out.println("Session closed");
    }
}

public class Main{
    public static void main(String[] args){
        try (PaymentSession session = new PaymentSession()) {
            session.pay(500);
        }
    }
}
```

```text
Session opened
Paid 500
Session closed
```

**Explanation:** `close()` is called when the `try` block ends, without a `finally` block. `PaymentSession.close()`
declares no checked exception, so no `catch` block is required.

### Closing Order

Multiple resources are separated by semicolons and closed in the `reverse` order of their declaration.

```java
class Resource implements AutoCloseable {
    private final String name;

    Resource(String name) {
        this.name = name;
        System.out.println("Open " + name);
    }

    @Override
    public void close() {
        System.out.println("Close " + name);
    }
}

public class Main{
    public static void main(String[] args){
        try (Resource connection = new Resource("connection");
             Resource transaction = new Resource("transaction")) {
            throw new IllegalStateException("Payment failed");
        } catch (IllegalStateException e) {
            System.out.println("Caught: " + e.getMessage());
        }
    }
}
```

```text
Open connection
Open transaction
Close transaction
Close connection
Caught: Payment failed
```

**Explanation:** Both resources are closed, last one first, before the `catch` block runs.

### Suppressed Exceptions

If the `try` block and `close()` both throw, the exception from the `try` block is propagated. The one from `close()`
is attached to it as a `suppressed exception`.

```java
class PaymentSession implements AutoCloseable {
    @Override
    public void close() {
        throw new IllegalStateException("Close failed");
    }
}

public class Main{
    public static void main(String[] args){
        try (PaymentSession session = new PaymentSession()) {
            throw new RuntimeException("Payment failed");
        } catch (RuntimeException e) {
            System.out.println("Primary: " + e.getMessage());
            for (Throwable s : e.getSuppressed()) {
                System.out.println("Suppressed: " + s.getMessage());
            }
        }
    }
}
```

```text
Primary: Payment failed
Suppressed: Close failed
```

**Explanation:** Neither exception is lost. With a manual `finally` block, an exception from `close()` would replace
the original one.

### Before Java 7

Resources were closed manually in a `finally` block.

```java
BufferedReader reader = null;
try {
    reader = new BufferedReader(new FileReader("payments.txt"));
    System.out.println(reader.readLine());
} finally {
    if (reader != null) {
        reader.close();
    }
}
```

The same logic with try-with-resources is shorter and safer.

```java
try (BufferedReader reader = new BufferedReader(new FileReader("payments.txt"))) {
    System.out.println(reader.readLine());
}
```

Since Java 9, an existing `final` or effectively final variable can also be listed, as in `try (reader) { }`.

## Best Practices

1. Catch the most specific exception type.
2. Never leave a `catch` block empty.
3. Preserve the cause when wrapping an exception.
4. Use try-with-resources for every `AutoCloseable` object you open.
5. Do not use exceptions for ordinary control flow.
6. Do not catch `Throwable` or `Error` in application code.
