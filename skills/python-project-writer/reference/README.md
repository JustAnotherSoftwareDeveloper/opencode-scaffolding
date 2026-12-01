# Reference Index

This index applies to production Python changes and the regression tests directly coupled
to them. It does not cover standalone test work, quality configuration, dependency or
environment decisions, or package artifact production.

Each route below leads with the question a reader brings and the clue that separates it
from the other route. This index maps questions to answer pages and answers none of them;
it states no mechanism and supplies no operating step. A route is a reading pointer and
grants no operation, tool, edit, permission, sequence, approval, or completion authority.

- **Which project facts bound this change, and how far does validation reach?** The
  deciding clue is a set of project facts that can disagree — interpreter and environment,
  declared support, resolved dependencies, collected tests, static checks, installed
  distribution — or a check whose covered artifact is unstated. Read [Change Design And
  Validation: Establish Effective Project Context](change-design-and-validation.md#establish-effective-project-context).
- **What can a caller observe after the change lands, and which of those observations does
  it alter?** The deciding clue is a returned value, a mutated object, a failure channel, a
  public runtime or type path, timing, or a side effect that a caller could answer
  differently. Read [Behavior And Caller Contracts: Five Caller-Observable
  Surfaces](behavior-and-caller-contracts.md#five-caller-observable-surfaces).
