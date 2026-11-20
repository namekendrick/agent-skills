# Good and Bad Tests: Swift

The same rules as every language, written with Swift Testing (`import Testing`). When the repo vendors a Swift Testing skill, such as `swift-testing-expert`, it covers the framework's API in depth; this file covers what makes a test worth keeping.

## Good Tests

**Integration-style**: Test through the module's public interface, with its real collaborators inside.

```swift
// GOOD: Tests observable behavior
@Test func checkoutConfirmsAValidCart() async throws {
  var cart = Cart()
  cart.add(.coffee)
  let result = try await checkout(cart, paying: .testCard)
  #expect(result.status == .confirmed)
}
```

Characteristics:

- Tests behavior users/callers care about
- Uses public API only
- Survives internal refactors
- Describes WHAT, not HOW
- One logical assertion per test

## Bad Tests

**Implementation-detail tests**: Coupled to internal structure.

```swift
// BAD: Tests implementation details
@Test func checkoutCallsThePaymentGateway() async throws {
  var cart = Cart()
  cart.add(.coffee)
  let gateway = PaymentGatewaySpy()
  _ = try await Checkout(gateway: gateway).run(cart)
  #expect(gateway.chargeCallCount == 1)
  #expect(gateway.lastAmount == cart.total)
}
```

Red flags:

- Mocking internal collaborators
- Testing private methods
- Asserting on call counts/order
- Test breaks when refactoring without behavior change
- Test name describes HOW not WHAT
- Verifying through external means instead of interface

```swift
// BAD: Bypasses interface to verify
@Test func createUserSavesARow() async throws {
  _ = try await users.create(name: "Alice")
  let row = try database.fetchOne("SELECT * FROM users WHERE name = ?", ["Alice"])
  #expect(row != nil)
}

// GOOD: Verifies through interface
@Test func createdUserIsRetrievable() async throws {
  let user = try await users.create(name: "Alice")
  let fetched = try #require(await users.user(id: user.id))
  #expect(fetched.name == "Alice")
}
```

**Tautological tests**: Expected value restates the implementation, so the test passes by construction.

```swift
// BAD: Expected value is recomputed the way the code computes it
@Test func totalMatchesASumOfPrices() {
  let items = [LineItem(price: 10), LineItem(price: 5)]
  let expected = items.reduce(0) { $0 + $1.price }
  #expect(total(of: items) == expected)
}

// GOOD: Expected value is an independent, known literal
@Test func totalOfTenAndFiveIsFifteen() {
  #expect(total(of: [LineItem(price: 10), LineItem(price: 5)]) == 15)
}
```

## One behavior, many inputs

Write one parameterized test rather than a copy per input. Each argument runs and reports as its own case, so a failure names the input that broke.

```swift
@Test(arguments: [
  ("", false),
  ("a@b.co", true),
  ("no-at-sign", false),
])
func emailValidation(input: String, isValid: Bool) {
  #expect(Email.isValid(input) == isValid)
}
```

## Mocking at the boundary

Mock only where [mocking.md](mocking.md) says: at system boundaries. In Swift the boundary is a protocol, or a struct of closures, that the module takes as a dependency. Use the dependency mechanism the stack's rules name.

```swift
protocol PaymentGateway: Sendable {
  func charge(_ amount: Money) async throws -> Receipt
}

// Easy to fake: the dependency is passed in
struct Checkout {
  let gateway: any PaymentGateway
}

// Hard to fake: the dependency is created inside
struct HardWiredCheckout {
  func run(_ cart: Cart) async throws -> Order {
    let gateway = StripeGateway(key: Secrets.stripeKey)
    // …
  }
}
```

Prefer a small **fake** with real behavior (an in-memory store, a gateway that records receipts you can read back through the interface) over a spy that counts calls: a fake keeps the assertions on outcomes.

## Time and async work

- Make the test `async` and `await` the work. Never sleep to wait for it.
- Inject the clock (`any Clock<Duration>`) wherever the code waits or reads the time, so a test clock can advance time without waiting.
- For a callback or event the code fires, use `confirmation`, which fails the test unless the event fires the expected number of times before the closure returns:

```swift
@Test func savingNotifiesObservers() async {
  await confirmation { saved in
    let store = Store(onSave: { saved() })
    await store.save(.example)
  }
}
```
