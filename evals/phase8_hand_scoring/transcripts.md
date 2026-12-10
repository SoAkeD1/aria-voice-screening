# Transcripts to score by hand

Score each transcript **before** looking at any AI score. Use `docs/rubric_ai_engineer.md` for what each level means. Rate only from what the candidate said; logistics (salary, notice, city) are not scored.

Competencies: **C01** Engineering; **C02** AI engineering; **C03** AI-assisted development; **C04** Business and design thinking; **C05** Problem-solving; **C06** Deployment and quality; **C07** Ownership and execution; **C08** Business impact; **C09** Learning and collaboration

## T01

0. Aria: Hi Ritika, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, yes, sorry, I was just in a cab, but I can talk.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yeah, sure, whatever is needed.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: So, I've been in IT for about a year, at first in testing and then they moved me to an AI project. I'm in Chandigarh, from Panjab University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune, hmm, I'm not sure, my family is here. Notice is 60 days. Expecting 15 or 16.
8. Aria: Your resume mentions a resume parser. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: So the resume parser, it was a team project, there were five of us, and the senior did most of the model part, and I was helping with, like, collecting resumes and things, and it was really a learning experience for me, I learned a lot about how these things work.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: The senior tested it, I think, and then it was deployed, I'm not exactly sure where.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Yes, I use ChatGPT, everyone does nowadays, right?
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The HR team, I think. They were happy.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Hmm, nothing major. Sometimes my laptop was slow.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My manager said I talk too much in meetings, haha. I'm working on it.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Is the team friendly?
22. Aria: Thank you for your time, Ritika. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T02

0. Aria: Hi Manoj, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Six months. Patna. NIT Patna.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Okay. Notice 90 days. 15 LPA.
8. Aria: Your resume mentions a movie recommender. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Used cosine similarity.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: It worked.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: ChatGPT.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: My friends.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Nothing went wrong.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: No feedback.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: No.
22. Aria: Thank you for your time, Manoj. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T03

0. Aria: Hi Ananya, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, absolutely.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Sure, that's fine.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Almost two years. I'm in Delhi right now, I studied at Delhi Technological University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune works, I've wanted to move there anyway. Three days in office is fine. I can join in 30 days, and I'm looking at 15 to 16 LPA.
8. Aria: Your resume mentions an LLM evaluation pipeline for a customer chatbot. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: We kept changing prompts and nobody knew if things got better or worse. I built an evaluation pipeline: 500 real conversations, an LLM judge with a written rubric, and I checked the judge against 100 human-labelled examples. It agreed with humans 86 percent of the time, and we fixed the rubric where it disagreed.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: Every prompt change now runs the eval in GitHub Actions and posts a score comparison on the pull request. The chatbot itself runs on Azure, and we monitor thumbs-down rates per day.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use Copilot a lot, but I treat its output like a junior's code. I review it, and for anything with numbers I write a test first.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The product team uses it before every release. We caught two regressions that would have gone live, and customer satisfaction on the bot went from 3.6 to 4.1.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: My eval job once marked a bad release as good because the judge prompt had a bug. I found it when complaints came in, fixed the prompt, re-ran the last three releases and added a few known-bad examples that must always fail.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I got feedback that I jump into building before agreeing on the goal. Now I write a one-page plan and get sign-off first. It felt slower, but we redo much less work.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Do you have an evaluation process for the AI features today?
22. Aria: Thank you for your time, Ananya. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T04

0. Aria: Hi Nikhil, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Hmm, okay, yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Around one year. Surat. SVNIT Surat.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Will see about Pune. Notice is negotiable. Expecting 18 LPA.
8. Aria: Your resume mentions an AI project. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: It's confidential, I can't share details. It was AI-related, using models.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: There was a proper process for that.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Yes, I use them.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The client used it.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Things go wrong sometimes, we fix them.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Feedback was good overall.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What's the joining bonus?
22. Aria: Thank you for your time, Nikhil. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T05

0. Aria: Hi Shalini, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, now is fine.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, that's fine.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: About eight months, at a small agency. I'm in Kolkata; I studied at Jadavpur University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune hybrid is fine. Notice is 30 days. I'm expecting 10 LPA.
8. Aria: Your resume mentions a document summariser. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Honestly, it was a simple project. I sent documents to an LLM with a prompt asking for a summary. The only issue was long documents, so I cut them to fit the limit.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: I read some summaries myself. It wasn't deployed; we showed it to a client as a demo.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT when I'm stuck, and I try to understand the answer before using it.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: It was a demo; the client didn't go ahead.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: I haven't really had a production issue yet.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I was told my emails to clients were too informal, so I use a template now.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What would a junior engineer learn in the first six months?
22. Aria: Thank you for your time, Shalini. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T06

0. Aria: Hi Sneha, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, sure.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: About a year and a half. I'm in Pune, I studied at MIT World Peace University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid is fine. Notice is 30 days, and I'm expecting 12 LPA.
8. Aria: Your resume mentions an HR policy chatbot. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: The chatbot gave wrong answers sometimes. I improved the prompt and tried a few chunk sizes, and the answers got better.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We tested it with some questions the HR team gave us, maybe 40. It's deployed on Azure, the company already had a setup.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT for coding help and debugging errors. I check if it runs.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Employees used it for leave and policy questions. HR said they got fewer emails.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Once the bot went down because the API key expired. I renewed it and told the team.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I was told to document my work better, so I started writing a README.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: No, I think it's clear.
22. Aria: Thank you for your time, Sneha. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T07

0. Aria: Hi Imran, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, absolutely, go ahead.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Sure.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Around two years. I'm in Lucknow, I graduated from AKTU.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid in Pune is fine, I'm ready to relocate. Notice is 30 days. Expecting 14 LPA.
8. Aria: Your resume mentions a fine-tuned classifier for support tickets. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: We fine-tuned a BERT model to route support tickets to the right team. The challenge was noisy labels. We used a state-of-the-art approach, cleaned labels with some rules, and the F1 improved to 0.82.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We evaluated on a validation set. It's deployed as a microservice, scalable, on Kubernetes, with CI/CD.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I leverage AI tools heavily for productivity, Copilot and ChatGPT. I review the output.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The support team. Tickets get routed faster now.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: A deployment once broke the service. I rolled it back and fixed the config.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I was told to focus more on business impact. So I try to measure results now.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the growth path in this role?
22. Aria: Thank you for your time, Imran. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T08

0. Aria: Hi Arjun, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes. I can talk.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes. Okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Two years. I am in Kochi. I studied at NIT Calicut.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: I can move to Pune. Three days office is okay. Notice is 30 days. I expect 15 LPA.
8. Aria: Your resume mentions a voice bot for appointment booking at clinics. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: The bot did not understand dates. People say 'next Tuesday' or 'day after tomorrow'. I wrote a date parser for these words. I also confirm the date by reading it back. Wrong bookings went from 12 percent to 2 percent.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: I tested with 200 recorded calls. I checked each booking by hand. We put it on a server with Docker. We log every call and we look at failed calls every week.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT for small code. I test it. I do not copy big code.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Clinics used it. Reception staff got fewer calls. One clinic said they save two hours every day.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: One day the bot booked two patients at the same time. I found it was a race condition. I added a lock in the database. I told the clinic and fixed the double bookings myself.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My senior said my tests were weak. I learned pytest properly. Now I write tests for each function.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What will I build first?
22. Aria: Thank you for your time, Arjun. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T09

0. Aria: Hi Neha, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, of course, happy to talk.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, that's okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: I have about a year, mostly in a support role. I'm in Ahmedabad, I studied at Gujarat Technological University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: I'd prefer fully remote, honestly. Notice is 60 days. Expecting 14.
8. Aria: Your resume mentions an image classifier. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: It was a really interesting project, I love computer vision, and I think AI is going to change everything in healthcare and education. I'm very passionate about it.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We showed it to our professor and he liked it.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I think AI tools are amazing, I use them for writing emails also.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: It was a college project, so mostly for learning.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: In college, our group project was late, but we managed in the end as a team.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: People say I'm a good communicator.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Do you offer work from home fully?
22. Aria: Thank you for your time, Neha. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T10

0. Aria: Hi Rahul, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: One year. Indore. SGSITS Indore.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune hybrid is fine. Notice 60 days, can try to reduce. Expecting 10 LPA.
8. Aria: Your resume mentions a sentiment analysis dashboard. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Data was imbalanced, most reviews were positive. I used class weights, and accuracy went up.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: Train-test split, checked accuracy. Deployed with Streamlit.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Copilot sometimes. I run the code to check.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The marketing team looked at it weekly.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: A data load failed once, I re-ran it.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Manager said to communicate delays early. I do that now.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the team size?
22. Aria: Thank you for your time, Rahul. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T11

0. Aria: Hi Siddharth, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, good time.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, fine.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: One year and eleven months. Jaipur. I studied at Manipal University Jaipur.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune hybrid, okay. Notice 30 days. Expecting 13.
8. Aria: Your resume mentions a text-to-SQL tool for analysts. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: The model wrote SQL with wrong table names. I gave it the schema with descriptions and three example queries in the prompt, and wrong-table errors mostly stopped. Complex joins were still a problem; I didn't solve that.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: Analysts tried it and told us when it was wrong. It runs inside our internal tool, someone else deployed it.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use Copilot for Python. I read it before using.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Business analysts. Some of them use it for simple queries.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: The tool once ran a very slow query on production. I added a row limit.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I got feedback to write tests. I wrote a few for the SQL validator.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: No questions, thank you.
22. Aria: Thank you for your time, Siddharth. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T12

0. Aria: Hi Aditya, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, tell me.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: I am having one year eight months experience. I am from Nagpur, completed B.Tech from VNIT Nagpur.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune is fine, hybrid also fine. Notice period is 30 days. Expected 13 LPA.
8. Aria: Your resume mentions a product recommendation model. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Cold start was the problem, new products were never recommended. I added content-based features from product descriptions using embeddings, so new products also get recommended.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We did offline testing with hit rate on past data. Deployment was done by the DevOps team on AWS, I gave them the model file.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT for SQL queries. I verify by running on small data.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Customers on the e-commerce site. Click-through improved a little, I don't remember the number.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Model training failed once due to memory. I reduced batch size and it worked.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Senior told me to write cleaner code. I started using black formatter.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: When will I get the result of this interview?
22. Aria: Thank you for your time, Aditya. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T13

0. Aria: Hi Rohan, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, fine.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Two years. Bengaluru. RV College of Engineering, then a fintech company.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid is fine, I'll relocate to Pune. Notice 15 days. Expecting 17 LPA.
8. Aria: Your resume mentions an invoice field extraction service. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Scanned invoices had tables split across pages. I compared a layout model with an LLM extractor on 400 labelled invoices. The layout model hit 95 percent field accuracy at a tenth of the cost, so we used it and only sent low-confidence pages to the LLM.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: Per-field accuracy on a held-out set, plus a weekly sample of 50 checked by the finance team. Deployed as a queue worker on Kubernetes; failures go to a dead-letter queue with alerts.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Cursor for refactors and test scaffolding. I run the tests and review the diff. I don't accept code I can't explain.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: The finance operations team, about forty people. Manual data entry went from two days a month to half a day.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: I shipped a date parser that swapped day and month for some vendors. I found it from a finance complaint, fixed it, back-filled 300 records, and added test cases for every date format we'd seen.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: A senior said I explain decisions too briefly in design docs. I now add the options I rejected and why. People ask fewer questions in review.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What does the first project for this role look like?
22. Aria: Thank you for your time, Rohan. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T14

0. Aria: Hi Karthik, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes yes, I am free now only.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Okay, no problem.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Total I am having two years of experience. Currently I am staying in Chennai. I did my BE from Anna University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune hybrid is okay for me, I can shift. Notice period is 30 days only. Expected CTC is 16 LPA.
8. Aria: Your resume mentions a document search system for a law firm. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Main problem was lawyers search with very long questions and old judgments are scanned with bad OCR. So I did two things. First, query rewriting, the LLM breaks the question into smaller searches. Second, I cleaned OCR text with a spell-correction step trained on legal words. Top-five accuracy improved from 52 to 78 percent on 150 questions the lawyers gave us.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: Those 150 questions we kept as a test set, and lawyers marked if each answer was correct. We deployed on an on-premise server because of client data rules, using Docker Compose, with daily backups and a health check.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT for writing regex and small scripts. But I test each one with sample inputs before using, because many times the regex was wrong for edge cases.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: About 25 lawyers used it. Research time for one case came down from half day to around one hour, as per their feedback.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: One time the index got corrupted after a server restart and search was down. I restored from the backup, then I found the restart was not flushing writes, fixed the shutdown script and added a restart test.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My team lead told me my code had no comments and was hard for others. Now I write docstrings and a small README for every module, and a junior could take over my module easily.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the tech stack used in the team?
22. Aria: Thank you for your time, Karthik. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T15

0. Aria: Hi Fatima, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, this is a good time, thank you.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, I agree.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: I have around three years of experience. I'm based in Hyderabad; I graduated from IIIT Hyderabad.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Moving to Pune is possible for me, and three office days are fine. My notice period is 30 days, and my expectation is 19 LPA.
8. Aria: Your resume mentions a tool-calling assistant for a logistics company. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: The assistant had to call our shipment-tracking and rebooking APIs. The model sometimes called rebooking with made-up shipment IDs. I added a validation layer: every tool argument is checked against the database before the call, invalid calls return a structured error to the model, and rebooking needs an explicit confirmation step from the user. Invalid tool calls went from about 7 percent to under 0.5 percent.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We had 300 scripted conversations covering normal and tricky cases, run in CI on every prompt or code change, with pass rates per tool. It runs on AWS behind an API gateway, and we trace each conversation step so we can replay failures.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use an AI assistant to draft code and documentation, but I always run it against the tests and check edge cases myself, especially error handling, which these tools often skip.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Customer support agents and, later, customers on WhatsApp. About 40 percent of 'where is my shipment' queries were handled without an agent.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: After a release, the assistant started replying in Hindi to English users because of a prompt change I made. I rolled it back within the hour, added language checks to the test suite, and changed our process so prompt changes need the same review as code.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My manager said I should involve the operations team earlier instead of presenting finished features. Now I share a rough demo after the first week, and we catch wrong assumptions much sooner.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: How large is the AI team, and who would I work with most closely?
22. Aria: Thank you for your time, Fatima. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T16

0. Aria: Hi Lakshmi, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, okay.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: I have one year. I am in Pune. I studied at Savitribai Phule Pune University.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid is okay. Notice is 30 days. I expect 9 LPA.
8. Aria: Your resume mentions a chatbot for a college admissions office. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Students asked the same question in many ways. I added more example questions to the FAQ data. Answers became better.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: I tested with questions from the office staff. We put it on the college website.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT for help. I check the code works.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Students and parents. The office got fewer phone calls.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: The bot gave old fee details once. I updated the data.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My teacher said my presentation was not clear. I practised more.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the office timing?
22. Aria: Thank you for your time, Lakshmi. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T17

0. Aria: Hi Deepak, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, I am available.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: I am having one year experience. Staying in Bhopal. Completed from LNCT Bhopal.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune I can come. Notice period is 30 days. Expected 12 LPA.
8. Aria: Your resume mentions a chatbot using the OpenAI API. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: I called the OpenAI API and showed the answer in a web page. There was no major problem, it was working directly.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: I tested by asking some questions. I deployed on my laptop and showed to manager.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I take full code from ChatGPT and run it.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: It was a demo for the manager.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: The API key was not working once, I created a new key.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Manager said good work.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the work timing?
22. Aria: Thank you for your time, Deepak. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T18

0. Aria: Hi Suresh, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Fresher, I did internship of three months. Pune. DY Patil College of Engineering.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid is fine. I can join immediately. Expecting 8 LPA.
8. Aria: Your resume mentions a stock price predictor. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: I used LSTM from a YouTube tutorial. Accuracy was 98 percent.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: I checked accuracy on the same data.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use ChatGPT to write code.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: It was for my final year project.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: My code had errors, I asked ChatGPT and fixed.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Teacher said to add more slides.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: No.
22. Aria: Thank you for your time, Suresh. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T19

0. Aria: Hi Pooja, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, please go ahead.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: One year. Pune. Sinhgad College of Engineering.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid is fine. Notice 30 days. Expecting 12 LPA.
8. Aria: Your resume mentions a chatbot. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: We used RAG with LangChain, vector database, embeddings, and an agentic pipeline. It was very scalable and production-grade, state of the art.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: It was tested and deployed on the cloud using best practices.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use AI tools for everything, they increase productivity ten times.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Many users used it and it gave a lot of value to the business.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: I always take ownership and give one hundred percent.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I always accept feedback positively, feedback is important for growth.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What is the salary hike policy?
22. Aria: Thank you for your time, Pooja. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T20

0. Aria: Hi Meera, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, now is fine.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, that's okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: About two and a half years. I'm in Pune, I studied at College of Engineering Pune and joined an insurtech startup after that.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Hybrid three days works, I'm already in Pune. My notice is 30 days and I'm expecting around 18 LPA, so that fits.
8. Aria: Your resume mentions a retrieval chatbot for insurance policies. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Answers kept missing exact policy codes like 'PX-204', because pure embeddings treat those as noise. I added BM25 keyword search next to the embeddings, merged the results with reciprocal rank fusion, and changed chunking to follow document headings instead of fixed 500-token windows. Recall at five went from 61 to 89 percent on our test set.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We built a golden set of 250 real customer questions with the right source passages, labelled with the support team. A nightly job runs it and fails the deploy pipeline if recall drops more than two points. It runs as a FastAPI service in Docker on Cloud Run, and we log every query with latency and the chunks used, so we can debug bad answers.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use Copilot for tests and boilerplate. I read every diff before committing, and anything touching data access I write myself. Once it suggested a query that skipped the tenant filter, and the tests I'd written for tenant isolation caught it.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Two hundred support agents used it daily. Average handling time dropped from about nine minutes to six, and escalations to the policy team fell by roughly a third in the first two months.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: A vendor changed their PDF format overnight and ingestion silently produced empty chunks. I noticed recall fall in the nightly run, wrote a fix the same morning, re-ingested the affected documents, and added a check that alerts when a document produces fewer than ten chunks. Then I wrote a short note for the team about what happened.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My lead told me my pull requests were too big to review properly. Now I split work into small PRs of a few hundred lines with a clear description, and reviews come back in a day instead of a week.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Yes, how does the team evaluate model changes before they go to production?
22. Aria: Thank you for your time, Meera. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T21

0. Aria: Hi Vikram, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yeah, yeah, now is good, I just got back from a walk actually.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, that's fine.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: So, um, it's been about two years and eight months now, I started right after VJTI Mumbai, and I'm in Mumbai, Andheri side.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune hybrid, yeah, that's fine, it's not far. Notice is 30 days. Salary, I'd say around 19 or so.
8. Aria: Your resume mentions a demand forecasting model with an LLM explanation layer. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Okay, so this is a long story. We had a forecasting model for a retail chain, and the store managers didn't trust it, they just ignored the numbers. So the real problem wasn't accuracy, it was trust. I added an explanation layer, the model's top drivers go to an LLM that writes a short reason in plain words, like 'Diwali week and a price cut last year'. But the LLM sometimes invented reasons, so I restricted it to only the drivers we pass in and checked every sentence against them. Adoption went from about 20 percent of stores to around 70.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: For the forecast we had backtests on two years of data, and for the explanations we sampled 100 a week and checked them with the merchandising team. It ran as a batch job on Airflow, every night, and the output went into their dashboard.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use Copilot, mostly for pandas stuff. I always check the shapes and run it on a small sample first, because it's very confident and sometimes wrong on joins.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Store managers, about 300 of them. Stock-outs on top items went down by around 15 percent in the pilot region.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Once the Airflow job failed silently over a long weekend and managers saw stale forecasts. Nobody asked me but I took it on, added alerts, a freshness check on the dashboard so stale data shows a warning, and a runbook so anyone could restart it.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: Feedback was that my demos were too technical for business people. I started opening with the business question and the result, and keeping the model details for the end. The next review went much better.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Yeah, how much of the work is new features versus maintaining existing systems?
22. Aria: Thank you for your time, Vikram. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T22

0. Aria: Hi Divya, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Yes, yes, go ahead.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, that's fine with me.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: So I've been working for, let me think, about one year and four months. I'm in Coimbatore, I did my engineering at PSG College of Technology and then joined a services company.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Pune would be a move but I'm open to it, three days is okay. Notice is 45 days, and I'm expecting around 11.
8. Aria: Your resume mentions a meeting summariser. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: So the summaries were too long, and people didn't read them, and also sometimes action items were missed, which was the main thing people wanted. I tried a different prompt that asked for action items first, with names, and that helped, people liked it more. I think we also tried a smaller model to save cost but it was worse so we went back.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We checked by asking the users if they liked the summaries. It runs as a Teams bot, the infra team set up the hosting.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Yes, I use Copilot. If the code works I keep it, I do look at it.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Project managers in our company. They said they saved time on writing minutes.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Once the bot posted a summary in the wrong channel. My teammate found it, and I fixed the channel mapping.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: I got feedback that I should test more before releasing, so now I test on a dummy channel first.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: What kind of projects does the team work on?
22. Aria: Thank you for your time, Divya. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T23

0. Aria: Hi Priya, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Um, yes, yes, now is okay.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Okay, yes.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Uh, I have, I think, one year and ten months. I'm in Pune. I did my degree at Pune Institute of Computer Technology.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Yes, hybrid is fine, I'm in Pune. Notice is, um, 30 days. Expected is 14 LPA.
8. Aria: Your resume mentions a resume-matching API for a recruitment platform. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Sorry, I'm a bit nervous. So, the hardest part was that matching was unfair to people who wrote short resumes. Um, the embedding similarity favoured long resumes. I normalised by section, compared skills section to skills section, and I checked results for, um, different resume lengths. The bias between short and long resumes went down a lot, the gap in scores was about half.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We had, um, 300 pairs labelled by recruiters as good or bad match, and I measured precision at ten. It's a FastAPI service on GCP, with, uh, monitoring for response time.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: I use Copilot. I, um, I check it with unit tests. And I don't use it for the matching logic itself.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Recruiters on the platform. They said shortlisting was faster, I think about 30 percent less time per job.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Once, um, the service was slow because of a model loading on every request. It was my code. I fixed it by loading once at start-up and I added a load test.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My lead said I should speak up more in meetings. I, um, I'm working on it, I now prepare two points before each meeting.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: Um, is there mentoring for new joiners?
22. Aria: Thank you for your time, Priya. The hiring team reviews every screening and will be in touch about next steps. Have a good day.

## T24

0. Aria: Hi Kavya, this is Aria, an AI assistant calling from UniAthena about your application for the AI Engineer role. Is now a good time for a short interview of about eight minutes?
1. **Candidate**: Uh, yes.
2. Aria: Before we begin: I'm an automated assistant, and this call is recorded and transcribed so the hiring team can review it. Is that okay with you?
3. **Candidate**: Yes, okay.
4. Aria: Thank you. How many years of hands-on experience do you have with AI or software engineering, and where are you based?
5. **Candidate**: Um, one year and two months. Bengaluru. BMS College of Engineering.
6. Aria: The role is hybrid, three days a week from our Hinjawadi office in Pune. It needs a notice period of up to 30 days, and the CTC range is up to 20 LPA. How does that work for you?
7. **Candidate**: Um, Pune, I'd need to think, but probably yes. Notice is 30 days. Um, 10 to 12 LPA.
8. Aria: Your resume mentions an internal Q&A bot over Confluence. What was the hardest technical problem in it, and how did you solve it?
9. **Candidate**: Um, the hard part was, um, the Confluence pages had a lot of tables. I, um, I converted tables to text, I think it helped.
10. Aria: How did you check that it worked, and how was it deployed?
11. **Candidate**: We, um, we checked some answers manually. It's on our company server.
12. Aria: How do you use AI coding tools in your work, and how do you check what they produce?
13. **Candidate**: Sometimes Copilot. I, um, check the code.
14. Aria: Who used it, and what difference did it make for them?
15. **Candidate**: Engineers in the company used it to find documentation.
16. Aria: Tell me about a time something went wrong and you owned the fix.
17. **Candidate**: Um, I'm not sure, I can't think of one right now.
18. Aria: Tell me about feedback you received and what you changed because of it.
19. **Candidate**: My lead said to ask for help earlier instead of being stuck. I try to ask after an hour now.
20. Aria: Thank you, that's all my questions. Do you have any questions for us?
21. **Candidate**: No questions.
22. Aria: Thank you for your time, Kavya. The hiring team reviews every screening and will be in touch about next steps. Have a good day.
