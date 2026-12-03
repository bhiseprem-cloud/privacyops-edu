# Technical viva questions

## Architecture and backend

1. Why choose a modular monolith for this capstone?
2. How does the React client communicate with FastAPI and how is OpenAPI generated?
3. What validation occurs at the API boundary?
4. How do you avoid SQL injection with SQLAlchemy?

## Data and privacy

5. Why normalize systems and activities separately?
6. Which changes need a transaction and why are audit events committed with the mutation?
7. Why model consent as grant/withdraw events rather than a mutable boolean?
8. How should retention expiration and deletion evidence be implemented?

## Security

9. Explain PBKDF2 salts and the signed session cookie.
10. What is broken object-level authorization and what additional checks would multi-tenancy need?
11. Why is SameSite=Lax not the only CSRF control needed?
12. How could prompt injection change model behavior, and how does quote validation help?

## Rules and AI evaluation

13. How does deterministic evaluation preserve reproducibility?
14. How are future-effective requirements represented?
15. Why is missing evidence not automatically a failure?
16. How should one compare manual, deterministic, and AI assessments statistically?
17. What does exact evidence-span validation prove, and what does it not prove?

## DevOps and research

18. What does CI currently run, and what should be added?
19. How do migrations differ from ORM auto-creation?
20. What are the synthetic corpus's validity limitations?
21. Which claims are supported by actual experiments versus proposed future work?
22. What would need to change before production use?

## New implemented feature slices

23. How is the privacy risk score calculated, and why is it a prioritization heuristic rather than a scientific measurement?
24. How do missing inputs affect the score and its confidence label?
25. How are data-flow edges tied to persisted systems and activities, and how does the API enforce write permissions?
26. What information makes a flow mapping incomplete, and what limitations remain in the SVG representation?
