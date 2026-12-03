# Fouad-Triplet-Conjecture
# Submission: Fouad's Triplet Conjecture & Empirical Verification

**Author:** Fouad Abdulhameed Al-Mam  
**Field:** Number Theory / Dynamical Systems / Iterated Functions  

---

### Abstract
This paper introduces an original deterministic sequence generated from an initial triplet of positive integers $(x_1, x_2, x_3) \in \mathbb{N}^3$. The sequence transformation relies on combining multiplication, addition, absolute differences, and digit-sum reduction. Through extensive computational verification across 100,000 distinct initial triplets, we hypothesize that every initial triplet stays bounded and eventually collapses into a finite, periodic attractor loop rather than diverging to infinity.

---

### Formal Mathematical Definition

Let $(x_1, x_2, x_3) \in \mathbb{N}^3$ be an initial ordered triplet of positive integers. For every integer $n \ge 4$, the terms of the sequence $x_n$ are generated recursively according to the following formula:

$$x_n = \text{SumOfDigits}\Big(\big| (x_{n-3} \cdot x_{n-2} \cdot x_{n-1}) - (x_{n-3} + x_{n-2} + x_{n-1}) \big|\Big)$$

Where:
* $\cdot$ denotes multiplication.
* $+$ denotes addition.
* $\text{SumOfDigits}(k)$ returns the sum of the base-10 digits of an integer $k$.

---

### Statement of the Conjecture

> **Fouad's Triplet Conjecture:**  
> For any arbitrary initial triplet $(x_1, x_2, x_3) \in \mathbb{N}^3$, the resulting sequence $x_n$ does not diverge to infinity ($\lim_{n \to \infty} x_n \ne \infty$). Instead, every sequence is bounded and is eventually trapped within a finite periodic attractor loop.

---

### Empirical Evidence & Computational Verification

To test the stability of the conjecture, a C++ algorithmic simulation was developed to simulate the iterative process and track sequence stability across various initial states.

* **Tested Sample Size:** 100,000 distinct initial triplets $(x_1, x_2, x_3)$.
* **Success Rate:** 100%.
* **Observation:** Every tested combination collapsed into a stable, finite periodic loop (e.g., locking into the attractor state at 20) within a finite number of iterations. No unbounded or diverging sequences were observed.

---

### Verification Code (C++)

```cpp
#include <iostream>
#include <vector>
#include <cmath>
#include <map>

using namespace std;

long long sumOfDigits(long long n) {
    long long sum = 0;
    while (n > 0) {
        sum += n % 10;
        n /= 10;
    }
    return sum;
}

bool testTriplet(long long a, long long b, long long c) {
    map<tuple<long long, long long, long long>, int> seen;
    seen[{a, b, c}] = 0;

    for (int i = 3; i < 5000; i++) {
        long long P = a * b * c;
        long long S = a + b + c;
        long long nextVal = sumOfDigits(abs(P - S));

        a = b;
        b = c;
        c = nextVal;

        if (seen.find({a, b, c}) != seen.end()) {
            return true; // Collapsed into a periodic loop
        }
        seen[{a, b, c}] = i - 2;
    }
    return false; // Unbounded/Diverging sequence
}

int main() {
    cout << "=== Testing Fouad's Triplet Conjecture for 100,000 Sets ===\n\n";

    bool failed = false;
    int testedCount = 0;

    for (int i = 1; i <= 100; i++) {
        for (int j = 1; j <= 100; j++) {
            for (int k = 1; k <= 10; k++) {
                testedCount++;
                if (!testTriplet(i, j, k)) {
                    cout << "[!] CONJECTURE BROKEN for triplet: (" << i << ", " << j << ", " << k << ")\n";
                    failed = true;
                    break;
                }
            }
            if (failed) break;
        }
        if (failed) break;
    }

    if (!failed) {
        cout << "[SUCCESS] Verified " << testedCount << " initial triplets.\n";
        cout << "All tested combinations collapsed into repeating attractor loops.\n";
        cout << "Fouad's Triplet Conjecture holds STRONG!\n";
    }

    return 0;
}

### Open Questions for the Mathematical Community

1. **Uniqueness of Attractors:** Does there exist a single global attractor loop (such as the cycle involving 20) for all initial conditions, or are there isolated local attractors for extremely large initial values?
2. **Convergence Bounds:** What is the theoretical upper bound for the number of steps required for an arbitrary triplet to enter a periodic loop?
3. **Formal Proof or Counterexample:** Can this stability be proven analytically through modular arithmetic, or does there exist a counterexample that leads to infinite growth?
