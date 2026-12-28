# Lab 2: Basic CI

## PR greeting removed

We removed the greeting step from the starter `ci.yml` because we don't need a PR greeting.

It also caused two problems:

- The unquoted `: ` in the `run` line made the workflow invalid, so CI never started.
- It put the PR title directly into a shell command, so a crafted title could run code in CI.
