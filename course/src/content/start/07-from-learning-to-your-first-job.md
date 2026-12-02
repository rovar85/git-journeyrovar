---
track: start
title: "From learning to your first job"
short: Getting hired
sub: What employers look for in DevOps, cloud, data and AI roles, how to turn this course into proof (a portfolio), how to write a CV that passes the first screen, and how to prepare for each interview round.
---

:::goals
- know what a hiring manager checks first for junior technical roles
- turn lessons and projects into a portfolio that proves skill
- write a one-page CV with results, not duties
- prepare for screening, technical and behavioural interview rounds
:::

## 1. What employers actually check

For junior roles, a hiring manager has a few minutes per application and asks three questions: **Can this person do the basic work? Will they learn fast? Can they explain what they did?** Certificates help you get noticed; **proof of doing** gets you hired. Proof means things they can open: a GitHub repository with a working project, a short write-up, a pipeline that runs.

## 2. Build a portfolio from this course

Pick two or three projects, finished properly, rather than ten half-done ones:

| Goal role | Project from this course | What to show |
| --- | --- | --- |
| DevOps / cloud | [Capstone](#capstone-1), the [AWS project](#aws-11), a [CI pipeline](#git-6) | a README with a diagram, how to run it, what broke and how you fixed it |
| Data engineering | the pipeline projects in [Data engineering](#dataeng-1), [SQL practice](#sqlprac-1) | the data model, a sample query, tests for data quality |
| AI engineering | the projects in [AI deep dive 21](#aideep-21), [AI security](#aisec-1) | an evaluation of your agent, the guardrails you added |

Every project README should answer: what problem, how to run it in one command, a diagram, **one thing that went wrong and how you fixed it**, and what you would do next. That last part is what interviewers ask about.

## 3. A CV that passes the first screen

- **One page**, plain layout (automatic screening tools read simple text better than columns and graphics).
- A two-line summary: the role you want and your strongest proof ("Built and deployed a containerised API with a CI pipeline and monitoring").
- **Skills** grouped and honest: Linux, Git, Docker, Kubernetes basics, AWS (EC2, S3, IAM), Python, SQL.
- **Projects** with results: "Cut build time from 9 to 3 minutes by caching dependencies" beats "Worked on CI".
- Use words from the job post where they are true for you; recruiters search for them.
- Links: GitHub, LinkedIn, a short portfolio page.

## 4. The interview rounds

1. **Recruiter screen:** why this role, your background, salary and notice period. Prepare a 60-second story: where you are, what you built, what you want next.
2. **Technical screen:** basics asked quickly (Linux commands, Git, networking, what a container is). The question banks in this course ([DevOps bank](#qbank-1), [AI bank](#aibank-1)) are built for this.
3. **Hands-on or take-home:** debug a broken service, write a pipeline, a small SQL or coding task ([DSA practice](#dsa-1)). Think out loud; say what you check and why.
4. **Design or scenario round** for mid-level roles ([System design](#sysdesign-1), [Scenarios](#scenarios-1)).
5. **Behavioural:** use **STAR** (Situation, Task, Action, Result) with real examples, including a mistake you made and what you changed.

When you do not know an answer, say what you **do** know and how you would find out ("I have not used Helm hooks, but I would check the chart docs and test it in a dev cluster"). That is a good answer for a junior role.

## 5. A weekly routine while applying

Five tailored applications a week beat fifty copy-paste ones. Keep learning one track, add one improvement to a project each week, and post a short note about what you learned on LinkedIn: recruiters search there, and it shows steady progress.

## Common misconceptions

- "I need every certification first." Proof of working projects and clear explanations count more for junior roles.
- "A long CV shows more experience." One focused page with results reads better.
- "Saying 'I don't know' fails the interview." Saying what you know and how you would find out is a strong answer.

## Practice (answers below)

1. Rewrite this CV line with a result: "Responsible for deployments."
2. Write your 60-second introduction for a junior DevOps role.
3. Which two projects from this course would you finish first for your target role, and why?

:::recap
- Employers look for **proof of doing**: working projects you can explain.
- Finish **two or three projects** with a README, a diagram and a story of what broke.
- A **one-page CV** with results; **STAR** stories; say how you would find out what you do not know.
:::

:::note Answers
1. For example: "Automated deployments with a Jenkins pipeline, cutting release time from 2 hours to 15 minutes and removing manual steps." 2. Background (one line), two things you built with the tools the job asks for, one problem you solved, and why this company or role. 3. Pick the ones that match the job posts you see most often; for DevOps usually a CI/CD pipeline and a cloud deployment with monitoring.
:::

```quiz
? What convinces a hiring manager most for a junior technical role?
+ Working projects you can explain
- A long list of tools
- A three-page CV
- Many unfinished projects
! Proof of doing beats claims.

? What does STAR stand for?
+ Situation, Task, Action, Result
- Skills, Tools, Achievements, Roles
- Start, Test, Apply, Review
- Story, Team, Answer, Reason
! A structure for behavioural answers.

? Which CV line is strongest?
+ Cut build time from 9 to 3 minutes by caching dependencies
- Worked on CI
- Familiar with Jenkins
- Responsible for builds
! Specific result with a number.
```
