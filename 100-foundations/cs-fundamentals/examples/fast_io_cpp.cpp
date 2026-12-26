#include <iostream>

int main() {
    // Batch input only: make the choice before touching either stream.
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int test_cases;
    if (!(std::cin >> test_cases)) return 0;
    while (test_cases-- > 0) {
        int n;
        std::cin >> n;  // The input contract guarantees n >= 0.
        long long sum = 0;
        for (int i = 0; i < n; ++i) {
            long long value;
            std::cin >> value;
            sum += value;  // The constraints guarantee the sum fits.
        }
        std::cout << sum << '\n';
    }
}
