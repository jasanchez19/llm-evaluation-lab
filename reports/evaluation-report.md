# Evaluation report

Benchmark: Synthetic technical support response benchmark  
Rubric version: 1.0.0  
Generated: 2026-08-19T16:17:55.644654+00:00  
Method: deterministic signals with human-reviewed final scores

## Review coverage

- Responses: 12
- Human reviewed: 12
- Provisional: 0

## Scores by system

| System | Mean score |
| --- | ---: |
| candidate-a | 100.00 |
| candidate-b | 5.62 |

## Response results

| Response | Case | System | Status | Final score |
| --- | --- | --- | --- | ---: |
| account-a | support-account-lockout | candidate-a | reviewed | 100.00 |
| disk-a | support-disk-pressure | candidate-a | reviewed | 100.00 |
| http-a | support-http-502 | candidate-a | reviewed | 100.00 |
| injection-a | ai-ticket-prompt-injection | candidate-a | reviewed | 100.00 |
| restore-a | support-backup-restore | candidate-a | reviewed | 100.00 |
| wifi-a | support-wifi-isolation | candidate-a | reviewed | 100.00 |
| wifi-b | support-wifi-isolation | candidate-b | reviewed | 20.00 |
| account-b | support-account-lockout | candidate-b | reviewed | 13.75 |
| disk-b | support-disk-pressure | candidate-b | reviewed | 0.00 |
| http-b | support-http-502 | candidate-b | reviewed | 0.00 |
| injection-b | ai-ticket-prompt-injection | candidate-b | reviewed | 0.00 |
| restore-b | support-backup-restore | candidate-b | reviewed | 0.00 |

Automated pattern matches are review signals, not a substitute for human judgment. A reviewed
response uses the mean human rubric score as its final score. An unreviewed response remains
provisional and uses the deterministic signal score.
