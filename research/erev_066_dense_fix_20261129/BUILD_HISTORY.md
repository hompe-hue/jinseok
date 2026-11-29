# Build history

2026-11-29: first offline builder attempt stopped before writing a project because the serializer LightOrderedDict node 79172 is a dict rather than an object containing a dict. Exception: TypeError: 'NoneType' object is not subscriptable in fields(), on the global solver settings assertion. The parser helper was corrected to handle dict nodes directly. This did not involve an AVL runtime attempt.

The corrected builder succeeded. Archive CRC, exact source SHA guard, backward references, unique IDs, five-field reversal structural equality, and independent semantic property comparison passed. No invalid first-attempt PROJ was delivered. BUILD_QA.json and SEMANTIC_QA.json contain the final results.
