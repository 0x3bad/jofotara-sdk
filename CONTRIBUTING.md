# Contributing

Contributions in Arabic and English are welcome. Open an issue with the relevant ISTD guide version and page before changing tax semantics. Do not submit real credentials, customer data, or government responses that contain personal information.

1. Fork and create a feature branch.
2. Run `composer install`, `composer lint`, and `composer test`.
3. Add synthetic offline cases for new behavior and edge cases.
4. Update both readmes and the spec with scope and limitations.
5. Open a PR describing changes, source pages and test results. No production network calls in CI.

Use typed PHP 8.2+ code, PSR-4 autoloading, explicit exceptions, no floats for money, and no new dependencies without justification. By contributing, you agree to license contributions under MIT.
