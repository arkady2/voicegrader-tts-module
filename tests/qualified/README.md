# Qualified integration tests

Original test implementations are preserved byte-for-byte.

The manifest records source provenance and SHA256.

Runtime contracts list candidate environment variables and absolute path literals.

These programs are integration harnesses, not independent pytest unit tests.

They require appropriate services, environment configuration, evidence directories and fixtures.

Original tests were executed in A04, A05 and A06. A07-A03 performs syntax and integrity checks only.

Real portable execution has passed on the qualification host. The final qualification evidence and reference transcript regression are available in [final qualification](../../research/s3-v1/final-qualification/README.md). A standalone reusable full-system qualification runner is not included in this package.

Private audio fixtures are not distributed.
