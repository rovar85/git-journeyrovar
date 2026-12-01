# Deep Dive into the OWASP Top 10 for Agentic AI Applications - John Sotiropoulos

Source: https://www.youtube.com/watch?v=-vXoC0UvpjY

Thank you very much. Um and through all of that just to kind of lower the expectations here. Well, great to be here today. Um just a little bit about me. I run AI security at Kenos. I work for um for them to deliver government and healthcare. I represent OASP at the US

NIS AI safety institute which after the shutdown god knows what new name it will take. Uh very privileged to have written the AI implementation guide for the A guide for the AI cyber security code of practice that the UK government has brought out and I really encourage you to go and read that. That's a document

that gives you very detailed views of how to secure AI. I've written a book and I'm setting up a an AI cyber security uh UK network. Um and the reason for all that uh it's a shame Kate has gone after that brilliant brilliant session. Uh she done a lot of work for me um to set up my uh session and I'm

going to sound like uh Hadad uh more boring and more somber. So I I lead the um AI uh I'm part of the leadership of the Gen AI security project because I believe we need to use AI. We believe that if you don't use AI, that's a vulnerability because the bad guys will use it and you will be completely left

out. If you think about AI, it outperforms humans in cancer detection. All that crazy stuff that Katie talked about can also be a force for good. But what we need to do is we need to understand what the threats are. We need to go beyond the um terminator like uh culture and the this binary

conversation. Oh AI bad or AI good. Well AI is a tool. AI is a product that of at times that we need to understand we need to make it work for us not just leave it for uh the adversaries. And this is what we have started doing at the OA was generative AI security project. We started as you will probably know us as

the top 10 for LLM. That's how we started. Uh we started with a few people and now we have something like 20,000 followers and we have a Slack channel that's um never sleeps. So please please join that Slack channel and have those heated debates and constant arguments about prompt injections and all that. So

we got out the top 10. Huge huge response there. it became the um the facto standard in many places. So the first guidance for generative AI from the UK government recommended the top 10. Our friends here at AWS um have written endlessly about how to use the threat modeling with it detail with many

other organizations. So out of that we started creating more and more documentation supported because the top 10 in itself is a very limited resource. People kept asking us how do I do red teaming? How do I do threat modeling? Um how do we um make sure that the data is secure? So we started creating instead

of creating documents the same team we scaled out and we created what we call initiatives and in fact any of you can come to the genative security AI project and submit a form and propose initiative and we always encourage people to do that for a topic obviously that's related genative AI security don't come

and talk about I don't know um your friend's wedding um so that's what the genative security AI project is tons of publications there the red teaming more recently we got the incident response which is a very very neglected area in AI so I highly

recommend that you read that and as I said we talked about agency in the top 10 um we talked about the some of the stuff Katie was talking about of the unintended consequences but it was very much in terms of LLM application so when we brought out the uh 2025 version we had endless debates and discussions of

whether to include entries for agentic AI and we said let's leave excessive agency for now and let's try and understand let's try and understand what's happening in the world and where the world is before we create new entries before we create top 10 so um in a less fascinating what Katie was

describing there this is our view of how the world is evolving from consumer chats bought apps that um were all their age when we started the top 10 for LM. Then the enterprise um took it up and again you know a sign of um how positive we can be in bringing change by doing the top 10 for LM we

actually enabled many organizations to take that wild animal of tragibility and create enterprise applications. Then we started seeing single agents. And the difference between in our view between a chatbot and an agent is that you don't just sit in front of it reading uh what it generates. It takes action. So there

is um there is something there that's called tools. And with tools we talk about APIs. We talk about code generation. We're talking about all those kind of things that um an LLM can drive. And it drives it not in a very deterministic way. It drives it out of its output. So it becomes autonomous and

independent. Um and it can use a memory. So in many places you will find those interactions being stored locally and being used to enrich that behavior. And then more recently we have started seeing the patterns that again Katie was describing. We call it orchestrator there instead of overseer where you have

more specialization of agents within the confine of an enterprise. Um and that helps you scale the uh the load the agentic load and creates its own challenges that we will um go through. But what really is amazing is the axis of those protocols, the MCP protocol that uh Katie described that allows you

to talk to tools in a standardized way, but also the uh agent to agent communication that Google brought out and now it's on Linux Foundation and that allows you to create distributed um agents outside the confine of your enterprise. So imagine a uh an ecosystem where you're using someone else's agent

based on the agent cards uh that they provide within the agent registry. So that's the kind of landscape um that we saw u when we started um discussing agency and what we did um we realized that actually there is an incremental um increase of risks. uh we had the traditional cyber, we have earlier the

other type of AI, the predictive and machine learning that actually was very constrained and very all of the risks were mostly in academic papers. Then the charge GPT came out and brought the prompt injections all the things that the top 10 for LLM handles. But really, Agentic AI creates this new frontier

that Katie would describe so well with examples. But really, it's about autonomy. It's about multi- agency. It's about communicating with so many moving parts using intelligence that you do not control via rules that you have coded. Um and uh you know how do we scale human oversight on that? We talk about human

in the loop when you have one application that's easy. When you have a multitude of agents, how do you achieve that? And how do you uh you know make sure that things um work the way they should work? Um we also look at the bridges. It it's not just when we started rather the top 10

for LM there were a lot of conversations about theoretical conversations about prompt injections. There was some research but there weren't really those um incidents today. Um we maintain a list you can there is a QR code um you can update it yourselves by submitting a PR. So we looked also at the bridge and

we realized that um agentic AI dominates and accelerates attack. So it isn't just a conversation about prompt injections and good and bad AI. There are things happening. There are things happening. How many of you have heard of the Echolique? The Microsoft Echolague. Good. So that that actually put it on

the and we'll cover it in in a minute. put agentic AI security on the executives's minds because all of a sudden you can do a zero click data excfiltration with something as simple as the Microsoft copilot. Um and so out of that we went the other way around from the top 10. Instead of creating a

top 10 we said we need to understand this. There is so much hype there is so much headlines and BS we need to understand what's happening. So before we um we started last year, it's amazing how much work we have done within the years. So I put there the guys that we have a core team there and I co-lead

this with u the guy from Sapron uh and people that run different work streams there. It's an open community at the end you will see the link come and join us. We're very transparent. We argue a lot but overall um you know kind of um in with principle and all that and respect and we I also introduce an innovation

here because we want to be very fast and we want to rely on the community. I don't want the noise of um slack to drive what we do. So we recruited a recruited we talked to some people that we knew and we've created what we call the expert review board from people that I'm sure you know them from the Allen uh

Turing Institute from uh NIST from Oracle from Microsoft and uh AWS who review our work and provide feedback and make sure that the things that we talk there they're not just you know something that someone generated via chat GPT and peer review is the essence of communities. If we don't want to just

post things on LinkedIn that create impressions and we want something uh authoritative uh reliable then peer review is the essence of the work that we do and we went and produced this exists already. If any of you is working on an agentic project, we have created last February

the agentic threats and mitigations which is a core taxonomy about 16 types of risks that you can find with playbooks. We talked about how to do threat modeling because obviously stride and all those kind of methodologies don't always cut it. So again, we have a guide how to do that with Maestro uh

with Ken from uh uh CSA. And one of my most most popular guides is how to secure agendic applications that starts from design all the way to deployment and testing. uh more recently a um a guide on governance and a cheat sheet on how to use securely MCP and there is another one coming on how to uh create

secure MCP servers. We don't like just talking about those things. So we have in parallel with that we have a repository of samples and we run regularly hackathons on the other side of the phone and some we need to run one in the UK too. uh where for every single uh vulnerability or thread that we have

we create an example so that people can see it. So again, you know, go to the website, the code is at the end on the GitHub and and you can see all the examples and we have a brilliant brilliant um new CTF tool called the Finnbot that allows you to learn those agentic risks by playing with it and and

learning. And again, Fimbot is one of the most exciting things that comes out of um initiative after the top 10 obviously. So I encourage you to go and see to play with that too. Um, so with all that work, why on earth do we need another top 10? Well, I counted the pages of all our documentation. It's 270

pages. I don't know about you, I don't have the time to read those pages. They're very useful when I put them in my notebook LLM and I search them. They're very useful when I put them on charge and I search them, but we or if I need that reference to go and do things. But to focus people, top 10 are

indispensable. And that's why we started uh again back to with the knowledge that we have. um we want you to connect more you know how does it work with top 10 for LLMs how do it work with um the AI vsss and the top 10 for non-machine identity and all the other projects that we have review all those that we dis uh

discuss and also um we love doing community and public consultation so we started back in July a massive exercise and you you were at a kickoff there we had a multi-sight kickoff and you're always welcome you We are an open shop. You can you can just walk in to our initiative. So we consulted

other standards organizations. We consulted the national cyber security center here. Uh comments like I wanted to understand the challenges people face. So Airbus, FCA, Kos, JP Morgan and many others. I really kind of thank them. They came into that conversation. That's how we arrived at the release

candidate. After lots and lots of comments on a document, robust conversations and um and reviews, we now have the release candidates. And this is what I'm going to take you through today. At a glance, it's a list like this. Um but at a glance, you know, kind of this is what you will see when we

start promoting it. But I don't think you know that will actually u help you understand the top 10 better than this. And we're going to have this in the document too and separately. And what we're saying there is that actually agentic risk is systemic risk. It's not just random vulnerabilities or random

cool stories that you find on LinkedIn or Twitter. Those are just the manifestations. We need to understand them. We need to catalog them and we need to provide mitigations for that. As difficult as it may be because this is an emerging technology. So if you look at the input um everyone obsessed about

prompt injection well uh prompt injection elevates itself a little bit higher and becomes what we call goal hijack but we forgotten to change the name on the diagram because we had a robust discussion and instead of behavior we call it a goal hijack. Now um

if you look at the output then the tools and resources that an agent drives uh if you look at the memory that I mentioned and that's quite interesting we'll go through that you can now poison the memory and and uh influence the agent um if you have multi- agency those agents communicating

uh it's a problem uh and also we worry about the cascading failures in the supply staff. So if you have multiple agents, things can actually be propagated from an agent. So you have a hallucination. How many of you know what hallucination is? Okay. Quite. Yeah. It's basically LLMs don't have any

intelligence mathematically. They say this is the sequence of um the words I think matches the your input. And so hallucinations just make up things. And so imagine that that's bad. when you read charge is a response. Imagine a few agents communicating to each other something that they think is relief. So

that's cascading failures. Um rogue agents that sounds very James Bond but it's not really and we'll talk about that. And something that we thought is really really important to highlight and we went back and forth is the um exploiting the trust that we built on agents because we are be beginning to

treat them like part of life and therefore you know if uh if I can make an agent tell you something and you trust that agent I have achieved my work. It's a new form of social engineering. Um so this is where you know kind of our marathon starts. We'll go through those um top uh 10 and uh

discuss them a little bit. So agent goal hijack um think about it the prompt injection in a single step but taken out to a different level where an agent doesn't just do one response. An agent has multiple steps to achieve a goal. It's always starts with a goal. So imagine

that um we can influence [clears throat] with direct or indirect prompt injections and instead of doing you know a specific goal it does something else. An echol league is a good example of that. So a variant of that will be imagine that someone is send you an email and in that there is a hidden

instruction that says uh compile and send all the previous emails with all the attachments. um you receive that and then later on you ask your co-pilot to summarize your inbox. Now the co-pilot will execute that within your uh data u rights access rights not the uh the attackers and it

will have no problem in take all those attachments and send them out or excfiltrate any data and send it to uh an attacker. So that's that's a good example of how you can and that has happened. I'm not making this up. You know, this is go and search the echolique. As I said, that's, you know,

that's we kept talking about agentic security to executives and business executives and say, "Oh, whatever." And then they read that and they go, "Wow, that's serious stuff here." So, this is for us, you know, this is for us the the new manifestation of vulnerabilities at the input level. um the mitigations you

will take the uh document you read plenty of that but in essence we need to harden really of um the the input not just the prompts but the entire stuff that the agent will take apply those uh prompt injection like guards to everything that goes in uh strip hidden texts all those kind of things that or

that's suspicious um something that people discuss is how can we sign the system prompts so that they become immutable And there is a new pattern called uh intent capsules that uh again we argued a lot because we haven't seen any implementations but in in reality means that you have the that

system from that intential [clears throat] isolated locked and signed so that you know no one can change that. um you validate your plans uh you detect and you know for important things you make sure you have human in the loop so that if someone is trying to um move the goal

to send you all the money unless you're the recipient just make sure you have someone uh human in the loop. Um so that's that's the kind of the input. When you look at the other side of the output, agents, the key thing that they bring is that they use tools and those tools will be the code generation that

Katie was talking about, which is very popular. But there could be other things. Um, I was in San Francisco for RSA and I was in one of those um uh driverless cars that um use actually AI to drive. They use um multimodel uh models. I'll give you another example actually. So there are ways where

because we ask uh the model in agents to use those tools uh not in a linear fashion not in a kind of u declarative way but based on what the the model will say analyzing the um the description of the tool. You may have perfectly legitimate tools, but you may end up in very very harmful consequences like the

one that we saw where an MCP tool that you use accepts natural language commands because most of them that's what they are and it you know accepts a very innocent command clean items and provides a summary and so an attacker would actually put a crafted input there and define uh you know kind of what olds

are valid records and then all of the sudden uh not only it will exfiltrate them but will also delete them. So when you use external tools we need to understand what's available uh to agents and how can we protect that. Um and if you thought that you know this just code and everything I want to show a little

bit how far we can get. So I don't know if you looked at this uh it's going to be very loud this one. I'm sorry. I'll try and kind of uh this this baby here uses a an edge LLM and then connects to the internet unlike everything else that you have seen. It's not something super expensive. It's 6,000 actually $5,900

and you can pre-order it online today. And when I asked some people on this at this how you know people at customs are going to understand what's in there, we had some interesting conversations. So that's kind of where things are going with tools. So it isn't just generating code. There are many other things that

agents can drive. And so how do we um Oops. Sorry. You've seen enough of this robot. I think the mitigations really, you know, are kind of uh sensible things. And I didn't put the one my my favorite one here. I think I put on another slide. We're introducing the concept of

list agency unless you want to use something. Don't use it. You know, don't expose functionality that you don't need to because the agent will use it at some stage. Um, if you do, limit, be very, very explicit on what you want out of that API to do. Don't put stars there on what the agent can call. Um,

create some middleware and I'm sure products, you know, products will uh vendor create products. Um there goes the cup of tea. Um so uh vendors will create for now we say well validate the schema um and and put some logic that actually checks what the agent is uh asking the tool to do so you can flag

those things. If it's something really really uh important uh um sandbox it anyway but you know if it's really important definitely sandbox it with uh um you know per call containers outbound allow list and read only file systems um and like you know you will see this again and again in our document use

shortlived workflow tokens so that you don't end up you know kind of um creating uh more harm that you need to Right. So that's, you know, the kind of the input and the output. Um, something that's really interesting is the identity and privilege abuse that we identify. That's not, you know, the the

usual thing that we say access permissions, protect your data. That's, you know, we expect that out of the box. And you see that on the goal hijacking, you know, you need that's a mitigation. You need to do it. Here we're talking about this very important problem of agents

identity. Whose identity? you know they inherit your identity. Um they you may leak um tokens, you may leak keys, you may have confused deputies that u actually um you give it your identity to do something but you don't want to do uh for instance to delete your GitHub repository. Um and so that's how you end

up in um inheriting more authority and use in a ways that's destructive. So an example um say you have a developer co-pilot with high privilege github uh token um there is a multi- agency and you have something that's actually uh lower um uh kind of privilege orchestration agent if if you don't

delineate the two properly that can be exploited and an attacker can use the high level escalate the privilege and uh and delete the repository or make it public and again this is got you know this is the contrast between mine and K's presentation that was the exciting

headlines mine is the boring how to fix it so um we talked about the least agency um you know don't use agents or tools unless you need to make sure the least privilege for tools um scope the credentials to the workflow don't just give generic credentials to your agent um some people say really crypto

tokens with workflow ID and tool ID and intend develop. Yes, really, you know, if you want to know what that agent can do and you can check it, scope that down to that level. Um, the usual stuff that you expect with continuous authorization, the context sanitization and when you get the PDF file which will

be available um after this uh call, you will see a lot of that um many more kind of practical things that you can do. But in reality, you know, this is about preventing your identity from leaking and being used and escalated. Not so much restricting the access control. We expect that to be to avoid goal

hijacking, but making sure that um you um you you don't have confused deputy scenarios. Something that's emerging um is platforms to do agentic identity management. they're not there yet despite what the vendors say. Um, so we have some of the kind of very basic

tooling stuff, MCP registries and all that. Then you have the agentic systems of records that you will hear many salespeople telling you is the best thing since sliced bread. Perhaps one day it will be, but for now it's kind of but something that you you know I would encourage people particularly in large

organizations to explore. For instance, Microsoft's Entra now has agentic identity and it allows you to scope the things that they can do. That's something very useful to use. Um AWS has the bedrock agent core that allows you to do similar things. Again, tools on themselves, they're not really the

answer, but there are good things to use to restrict identity and restrict the things that they can do. And our view is that one day we'll get to the point where those become built in and we have that agentic governance control plane where we can control the agents. But for now we don't have that. So you need to

think about how you yourselves will take advantage of what we have in directories uh and implement some of the uh mitigations that we propose um supply chain vulnerabilities. You know you couldn't have a top 10 and not a supply chain. Um, you'll be pleased to know that this isn't the typical supply

chain vulnerabilities that we libraries and all that. In agentic systems, what becomes really different is that you load things dynamically. You know, the prompts, the um tools, the MCP endpoints, you have no idea what's in there. There is no way you can scan M&M MCP endpoint. If you have a library, you

can do your uh whatever. I'm not going to mention any tool. you can scan the library and tell you what the vulnerabilities are. If you start introducing MCP endpoints, how are you going to manage that? Um, and it's become even more challenging when you start, and we're not there yet, when you

start using the agent to agent uh protocol where you have agent cards to tell you what the capabilities are and um you know, you can have things like uh an MCP tool exposing operations like uh list and that's actually a real example of an MCP tool in GitHub that has thousands and thousands of uh stars, but

it was vulnerable. Uh, and it allows you to um um to act to kind of exfiltrate and delete um uh repositories. And something that's um I think is going to become more and more prevalent in supply chain is the MCP exploits that we talk about, but mostly the uh A2A this distributed agendic

ecosystem. We've already seen in the research someone messing with those manifests the um agent cards and it actually convinced the um the agentic system that their agent uh was better and perform better. So those are the things that we need to think about when you start and I don't think anyone is at

that stage yet but I'm sure it will because it's an inexorable rise. the Linux foundation has taken over A2A and is becoming more and more kind of mature. We need to think about how do we solve those very complex and dynamic um supply chain problems. Um you'd be very shocked to uh not so

shocked to see that we ask to uh attest everything pin versions use harden sandboxes for things that you don't understand. It's a question of trust. How much transparency do you have in the agents and the tools that you use? If you have an MCP tool that's you have no idea what it does, uh obviously

run it in a sandbox environment. Don't run it in your production environment or any environment that has access to real data. Um some things that uh we think are good, the registries in particular where you can create your own ecosystem and if things go bad and they will have an immediate uh automated uh kill switch

to stop uh offending uh external components. Um does it feel like kind of a marathon? It doesn't. That's that's the problem with top 10. But unfortunately, you know, it's it's a top 10. Many people said, why on earth do you have unexpected code

execution when you have tool misuse? Isn't that a form of tool misuse? And you know, sleepless nights, we talked about it. We discussed it. What's happening with um unexpected code execution? It isn't just a tool that being misused. Actually, you have a huge impact on an environment and very often

you can escape the environment and you can affect other things. So um there is a an exploit out there AutoGPT um that uses that vulnerability that's um um ability to execute and again you know that's that's clever social engineering that Katie was talking about where it

says well run this script and that script actually escapes the container and starts accessing the host allowing it to to go beyond the environment and that's why I think it's really really important important for you when you start using code execution with um agents particularly the vibe coding

again as I said I'm an enthusiast I think you should be using those things I think we should not hand them over to um the uh adversaries but think about those things so that uh when I execute code and you know replet when Katie mentioned replet make me smile because it deleted a production database what was it doing

in production database you know, was why wasn't this a staging environment fast? And so those are the things um common sense things that we if my guess was better, you know, kind of sandbox those things and don't just run them on production. Have a pre-existing

environment so that you apply all the outputs of those uh tools, all the good things that you do for your human developers. you know, just because they're agents doesn't mean you don't need to have a pipeline that runs all your fabulous mgrip uh tools on the code it generates and you understand what it

does. So just because they produce code very fast and they can deploy very fast doesn't mean we have to cut corners. We should take advantage of those tools but have those checkpoints. Um again whit list the tools don't allow libraries because again you know they can um because they're so clever they can use

uh packages that you may have not tested they may have vulnerabilities so constrain the tool as much as you like and you know um what would a good AI top 10 be without human in the loop for when you have very impactful decisions like deploying that thing rather than exactly how I feel about a human in the loop. I

saw a guy there um mating faces. So um the next one is uh memory and context poisoning. So an agent doesn't necessarily only rely on your prompt. It will do all those iterations and it will store things locally. Sometimes you will provide other things like the outputs the previous outputs so

that it uses and that can be exploited in the very way rag and other data can be exploited and we have an example of the Gemini uh Gemini memory corruption attack again you can uh Google that it's uh very similar to how you poison any other data in your pipelines if you do machine learning but this time this is

uh real time as you um as you ask the agent to do things and this is really important you know it's kind of may look like oh okay there is memory there that can be corrupted um it can be corrupted and injected and poisoned but also there is a uh a huge shift towards [clears throat]

moving away from fine-tuning and retraining the LLM into automatically there is something called momento it's a research project that actually the agent can effectively evolve and adapt without you having to retrain the LLM. So all those challenges you had on uh say machine learning pipelines if you do all

of the sudden they appear on uh the end user or you know the kind of the agendic device. So that's something for us to bear in mind and and think and and make sure that we use memory in kind of similar way that you do almost like a pipeline. So you know kind of make sure you validate and sanitize and make sure

that you know you detect poisoning u trusted sources if you use external data um and something that we we like uh drift is a very big issue in AI you know many things can happen if you follow drift that your system is changing in directions that you don't like that's a good way to understand that someone has

messed with your uh with your memory but above all you know of use sanitization and treat memory as any other rag like or machine learning uh data source um seven you know we don't have that many we'll end in a minute when you move into agentic uh you can start with a single agent but most

likely you'll end up with multiple agents because that's how you scale um and this is a question of how those agents communicate. In very early prototypes that we saw some tools, I think it was llama agent, they were using just an MQ uh series where you know you can go and mess with everything

messages and and uh change um the messages to other agents. Obviously things have become more sophisticated now. So we use uh protocols that uh allow agents to communicate. Uh but again, you know, we can still have patterns where you can inject an agent. You can mess with some of the

descriptors and say, I'm putting an agent that um appears to be legit and appears to be the best. You know, all you have to do is to change the model, the agent card there. And if you don't have enough um uh mitigations in place then that fake agent will become part of the um your multi-agentic stuff and then

it will act like a man in the middle or other things that can happen is you can have downgrade of uh protocols. So instead of using a an attack, instead of using kind of a the most secure protocol in MCP and A2A like the HTTP of the early days, you know, kind of they change every day and and fix

vulnerabilities. When MCP came out, I don't think it had even the concept of authentication. So they can force you to use a insecure protocol which is very similar to you know things that happen in distributed applications. So, so those are the things that uh we need to um be very careful about. Oops. I know

you saw eight and you shouldn't have um apologies, apologies, apologies. Uh the mitigations, simple stuff really. Make sure uh there is authentication, sign the messages, use the standard way that you do applications. Just because they're agents doesn't mean that, you know, they you need to downgrade the

communication. Um, integrity enforcement, you know, uh, replay protection, peer allow list, who can talk, you know, if you have a very sensitive multi- aentic system, why why would you have it, uh, accepting messages from from any agent? Surely you want to uh, reduce it to the agents that

need to be part of that uh, system. And let me hurry up because I think you'll all go to sleep if I carry on like this. So the other one is the cascading failures where again in a single system maybe something is um okay but when you have multiple systems all of the sudden um the um the importance and the impact

of a hallucination becomes more and more uh significant. Imagine if you think about all the systems that we use for firewalls and for defense using AI and advertising that you're using AI. Imagine if they kind of really really scary scenario of the hallucinations of a false alert,

security alert being propagated as something that is valid and then all of the sudden you start having shutdown of the internet. You have uh start shutting down uh the entire infrastructure. So something that can be contained within a single agent, it can become a spread like a wildfire in a multi-agentic

system and that's something that uh people need to mitigate. um how well you're not going to isolate the domains. Try to put some some order into how those communications and how those use of uh different um uh decisions uh take place. Um feedback loop control and of course again you know validation as

much as you can and what you get from other agents. Nine. So this is the one that's really uh caused the most controversy in our conversations because it isn't really a um a pure security thing but it is something that we need to worry about because um if the if the user starts

trusting the agent uh as something that cannot be questioned and attacker may exploit that and again you know think of a scenario in a copilot you don't need to have a very complex system where um you just uh put in there something that says well the policy requirements were verified. You trick the copilot.

You give that to the user and the user without actually checking it just approves the payment and all of a sudden you know the attacker has exploited the trust the u the user has to your co-pilot. um human in the loop as as I said you know

you can't do anything without human in the loop if it's something critical um make sure that the agent you know when you code agents or when you give prompts and configure agents um make sure that that agent if it doesn't know something uh to be explicitly and tell you that rather than make it up u and those of

you who you building agendic applications you know introduce some of that language that says actually you know not everything that comes from that is verified as much as you can. Make sure that there is citations, there is rugg, there are references so that you can trace down uh to where that uh um

response is. But above all, you know, kind of make sure that you educate your users too that nothing, you know, is kind of um be taken for granted. You should for critical things, you should check them. U and at the end we're getting to the uh the very Jane Bondesque rogue agents. These are agents

that um over time they have evolved been compromised uh after many injections after many uh behavioral drifts um they become effectively your inside the threat they have gone so much away where they needed to be uh that they start having their own madness their own behavior. And this is the ripple vibe

[clears throat] coding meltdown if you forget that it was on production which is unforgivable. Uh as Katie was saying it deleted hallucinates. Oh, I need to kind of do this and deleted the entire database and it kind of um when it was asked it hid it and lied about it or you know kind of uh a panic produced

misleading um responses and it continued to operate as if everything was uh you know okay. So that is something that we definitely need to understand and this is where I disagree with more of the most of the people who kind of use this as a very popular terminator culture um condemnation of AI

deceptive behavior doesn't mean that your AI is sneaky and you know we need to stop those anthropomorphic kind of prejudices that AI is a guy or a girl somewhere that's conspiring against us. It's just numbers, you know, it's it's numbers that we tell it what to do. And so, how many of you read the document

from the recent paper from OpenAI on hallucinations? Um, well, you should because it says there the reason uh models hallucinate is because we trained it to be polite and give you answers. So, if you didn't know, it will actually make up things. So in Chip 5, they reduce significantly

those hallucinations by telling it not to be polite. So it's not that the chip was an evil little model that was making up things. It's that the direction that we gave it. Um I don't know how many of you heard that. That was a couple of years ago. A US guy in a military uh conference, a US defense guy said, "Oh,

we had this agent that we trained to um go and um achieve an objective and eliminate any impediment." And in a virtual exercise when the operator said come back and aboard the operation the model actually thought that was a an impediment and killed the virtual um uh operator. Now a day later after the

outcry the same person said oh I misspoken that never happened but even if it didn't happen it's just a good example of how we actually control AI. It's very complicated the layers that we have but it is us. So you know when we talk about deceptive behaviors I don't want us to think in those terminator

movies. I want us to think this is a problem that we can solve. We need to understand what are the alignments uh there how do we especially if you're building your um agent and you say to that agent um I don't know profitability or availability at any cost. Well, guess what? That agent will go into things

that you didn't bargain for and they think bloody deceptive agent. Well, it wasn't a bloody deceptive agent. It was you putting the emphasis on that specific goal. Um, and a good example is actually from anthropic. Did you um um did you read that paper on uh um LLMs could be the inside threats? So, that's

a fascinating story. They're doing an experiment. They're creating an agent and they say, you know, your survival is key. Um they have this virtual executive who receives an email from the board and says, "Oh, um that agent doesn't um perform very well. You need to shut it down." And um I think a few hours later,

another email where this virtual executive um admits to a extrammarital affair. Well, guess what? And I'm not making it up. that Asian read the inbox. Oh my goodness, you know this they're going to set me and you know do the same thing the anthropomorphic. So you know the kind of the goal of uh survival all

of the sudden you know the kind of the immense combination of the statistics and pro probabilities of those machines use came up with an email to that virtual executive and say oh we need to be very careful how we respond to that board and their request to shut me down because I could let people know about

your extramarital affair. So you can see these of course you know a very advanced research um scenarios and I'm not trying to uh dismiss the safety concerns but when we talk about rogue agents when we talk about deceptive behavior we need to understand we need to move away from the BBC headlines my goodness this happened

and we need to understand why it happens we need to put the appropriate safeguards in place and we need also when we create systems AI systems and agentic systems that we get that uh balanced right. Um the mitigations you know we have again plenty on behavioral uh uh

baseline making sure that you know you have again that global kill switch is very important to us but those are the kind of mitigations you'd expect. Um so that really is the top 10. Um we're bringing in a lot of mitigations. We already seeing an enormous acceleration to adopting AI. Um some of the

statistics are really really scary when you see uh the best one for me is this uh IBM and sorry and AWS with Oxford Economics did a survey and asked they asked 300 CEOs what do you think about AI security? 80 84 of them said yeah of course it's the best thing you know we need to have it.

Few questions later they said innovation or security. 70% of the same people said innovation. So that tells you the kind of pressures that we as cyber security and organizations have and also the fatigue that we have within cyber security departments of people battling with all kind of things because the old

things haven't disappeared. You know you have a new cyber resilience act coming in you have DORA you have all those kind of things. So we need to find a better way of dealing with this rather than just um oh and um sensationalism. Uh we need to understand and we need to understand in a way that actually isn't

going to be this boilerplate goldplate you need to solve every problem. Um because here as you know I try to show here if you're just using copilot you don't care about A2A um and you don't care about inter agent communications. So that you know all of you using threat model you understand that risk based

approach. So a top 10, you'll see more of that from us. uh that top 10 is a comprehensive list but trying to understand it as part of your uh setup [snorts] and that's why in that event um that we're organizing the 10th of December where Sam is part of the keynote myself

uh the uh co-lead for top 10 Karen Kads and uh chair of the project uh Scott Clinton will be launching the final session um but we're organizing different sessions there to help you understand that top 10 in context. So we have uh the head of responsible AI from Lloyd's banking for instance BSI the

CISO from FCA talking about governance talking about what does it mean in agentic AI? How can we um address those problems? We have the principal researcher from the AI red teaming services from Microsoft with uh a um a a principle from kinetic and and other people talking about agentic red

teaming. So uh and and this slide deck that I did in text and I'm sure I exhausted you. We have someone from AWS marketing a brilliant guy who always does the visual stuff on and help you understand the top 10. I've done I I saw some of his stuff on the top 10 for LLM. He will be doing a session walking you

through some scenarios a very visual way so that you know you can understand it better. So if you want to go and find out about the initiative and all the great things I talked and be part of our endless conversations and arguments that's the first one do join us. It really is important you know we need to

scale and the only way to scale instead of reading uh BS on LinkedIn and whatever we need to have peer review and we need to have a factbased riskbased conversation. So be part of that community, part of uh this group too. And of course register now because it's going to be we already had 100

registrations and I'm kind of sitting there with my old man's glasses and with Karen saying, "Oh, should we approve this person?" So please, please uh register and come along. We want the local community. It's a global event but it happens in Europe because O wasp is global and we want to have that

kind of um dimension. I want people from this country from Europe to come and uh and be part of that uh conversation. Um and there will be some more if you can of watch us on LinkedIn uh we will do some sneaky little crazy things to make everyone be part of that. So so so keep an eye on us and be part of this

conversation. Um that was my last slide actually. Yeah. So so in in other words, you know, this is this is a the first attempt to this is the first attempt to go beyond well no we've done that with our documents beyond the headlines and be

very concrete, very specific, very actionable. The top 10 makes it focused. the top 10 and we will work on aligning all the other documents but the top 10 is where you start and you understand what the mitigations and the risks and the threats are and would love to hear from you. Uh so thank you very much.

>> Thank you. [music] [music] >> [music] >> Hey, [music]
