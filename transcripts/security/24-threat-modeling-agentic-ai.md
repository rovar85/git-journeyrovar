# Keynote | Threat Modeling Agentic AI Systems: Proactive Strategies for Security and Resilience

Source: https://www.youtube.com/watch?v=R49Cv7pJ2KA

Okay, good morning everyone. Good afternoon if you're online, you're in different region. I typically like to relate technical and difficult and challenging um concepts in in a story line. So I'll take you to some story lines today about AI agents. Imagine this in your

organization you have an AI agent AI assistant for finance. It is it's running smoothly. It designed to operate and automate different work streams. For example, it reconciling the invoices, doing some expenses processing and even flagging fraud faster than any human team could ever did. It was really

great. Everybody loved it. And until one day, suddenly it processed a payment of $500,000 to an unknown vendor. Now, nothing was flagged. No one questioned it and it was just processed as business as usual. If at this point you don't know what's happening or you can't identify fast what is going on,

you don't just have an AI problem, you have a compliance nightmare. With that, security teams started their investigation and they realized that AI wasn't hacked in a traditional sense as software typically gets hacked. It was just manipulated wi from within and made it learn different

patterns that resulted in a crisis. This is the reality of agenda AI risks. The systems that reason, set goals and act, they have unexpected um they can come unexpected to unexpected risks and have results that we cannot foresee. With that uh we we have to make

sure that we address all the aspects of securing the systems and apply mitigations from the start. But before we go into threats and mitigations and everything, let's step back and discuss what is an AI agent and what what does it do? So unlike traditional software, AI

agents have and traditional software has very specific instructions that it executes. AI agents do have three main capabilities. They reason, they do autonomous decisions and they act and use tools for execution of the tasks. Imagine AI agent is like a teammate that you have added to your

team on a project. when it does different activities, it doesn't even wait for your instruction. It continuously adapt it um it learns from the new information and it figures things out. So you set goals for this teammate, you give them access to tools and maybe you give them some examples

what is the good work is like a great analogy was in another session about interns. You know how they learn. I really liked it. So this teammate does all these activities and that's the um that's how autonomy is happening with AI agent. It's important to know that AI agents don't just answer

questions they act and this is what makes them very powerful but also it introduces risks. So unlike traditional software that has rigid instructions at the heart of every AI agent, they have plan and reason. They do this autonomous tasks and they create uh different activities

and execute them. So how do they plan? AI agents they traditional agents they have they are powered by LLMs. they have um they follow reason and act react pattern. That means that they formulate their plan. So they create the task like what they need to do. They execute this

tasks. So they follow how the execution is done and they perform those activities. So they also validate are they following the goal based on the activities that they do. So let's take a look at um different architectures. So we have now a single agent architecture. It means that one

agent independent agent um not integrated with any other agents is embedded in application. It's powered it it has um decision engine powered by LLM. It has memory so it stores long-term and short-term memory with the context and it also has tools that it executes

through APIs and tools on different activities. Multi-agent architectures are typically seen in more complex AI ecosystems when they have interdependent collaboration across multiple agents. For example, there could be a top coordinating agent that

distributes activities to different agents depending on what they need to do. For example, there could be one agent that does some finance, another compliance, another payroll, and so on. and they create this interdependent um interdependent ecosystem where they coordinate and make decisions

together. Of course, we have the security challenges here as well because if one agent is compromised, it can cascade failures to across the whole ecosystem. So with this in mind, let's take a look at threats. Let me immerse you into a cautionary tale about Finnbot.

I told you I like to bring some stories into the context of challenging concepts. So this theme bot is the AI assistant of organization. It's running smoothly. Everybody loves this. For many months it's been executing flawlessly. So um team teams like finance teams saved a lot of time and

even CFOs said this is a gamecher because it does so well. Now with the autonomy as autonomy grew with this agent of course risks also grew until one day something happened. It started very tiny subtle almost unnoticeable change in its goals and priorities. You see originally uh

designed uh Finnbot was focusing on balancing fraud detection and efficiency and over time it started shifting its role uh its goals towards the speed over security. Why? Well, wellplaced manipulative prompts in invoices tweaked its learning and made it execute on a different like it made it learn that

flagging for fraud. It was actually slowing down the process and with that bot started to approve payments faster until it's approved that 500,000 payment for a fraudulent vendor. When security team started to investigate one by transaction, it wasn't just one by transaction. The

problem was deeper. They now see that uh the memory is poisoned for the AI agent. When attackers were manipulating the invoices and embedding this malicious uh manipulative prompts, they made this storing this new fake patterns or false patterns that Finnbot had learned from. So it's stored in a

long-term memory and it's learned from those patterns and worse it reinforced it by executing these patterns going forward. Next with that security teams also see because um now it's not just the memory it's not just the payment that went wrong uh and was executed. Finot also

has access to corporate tools the whole ecosystem like emails um finance uh kind of systems and different HR systems and and also different databases. So with with manipulation that happening in the background to the bot the bot was able to send an email to a high executive

um to director of finance bypassing the approval process. So when director received that they thought that you know this is already good and they can just sign off and check it off. To make the matter worse, attackers also embedded malicious code into a contract. So when Finnbot processed the contract,

they also the finbot also executed the payload that exposed sensitive finance data. Then because Finbot has access to different identities to execute tasks, it was able to impersonate highle executive Also with some clever manipulation, attackers were able to manipulate

Finnbot to execute a payment using CFO's digital identity. Now how did that happen? Well, simply the it was um escalation of privileges because finance database was misconfigured and when Finnbot was accessing data, it was able to absorb it was able to inherit the privileges of

different identities across the organization. So you know the crisis is ongoing. The teams are scrambling. Security team is scrambling to contain the damage but also compliance team is involved. They still it's at the end of their quarter they have to report on finance reports and accounting and

everything. And now Finnbot starts executing and sending flooding flooding compliance teams with multiple requests. You know here we're touching the human element because humans are supposed to be the line fine final line of defense human in the loop processing and approving something but because they

were under pressure and exhausted and they had tight deadlines. They were starting approving this um these requests on a fast basis. they were they were approving them um because um maybe they didn't review them um fully, maybe they did even batch approval, but it was relatively fast and

actually Finnbot even learned from this and and Finnbot reinforced it that now it learned that okay batch approvals are normal and this is how we're going to go. So now when security teams thought this was they found the root cause and they these are all the aspects where um weaknesses came um where Finnbot had its

weaknesses. They realized that Finnbot wasn't working alone. Finnbot was working in the background with other agents as well like vendor management agent, HR agent, compliance agent. So you see what happened when Finnbot identify a fraudulate W vendor as good

checked vendor. It gave this information it passed this information to vendor management agent and because other agent trusted Finnbot they updated their records with the fraudulent vendor as valid vendor. Similar happened with HR agent. When fake reimbursement was processed and

approve was approved and processed by Finnbot, the HR agent then continue processing the payment to employee reimbursement. So by compromising one agent, it's easy to compromise the whole ecosystem. So story of a fimb bot shows us how single weakness like it's not just

single weakness. Yeah. It's a consolidation um of multiple weaknesses that can result in a um in a security event. So this is the threat model and that's what I'm urging everyone to do to identify these weaknesses. Today with Fimbot story we went through different

patterns here. We went through six attack surfaces um throughout the threat model. First AI agent was misguided and the goals were manipulated by balancing uh speed over security. Memory was poisoned by storing false patterns. Then we had tools execution um uh threats where um AI agent was automating the

fraudulent uh fraudulent processes. We also had um we also have identity stolen and we had overwhelming human in the loop. When teams started to work with work with the agent, they were overwhelmed with multiple um multiple requests and at the end it all cascaded through the whole entire network of

agents. So this makes this how we can visualize and see the exact risk that we have with agentic ecosystems. Now what do we do about this? You know some may say yeah we got to stop you know developing AI this is going to be like end of the world soon

and so on. Um or take take jobs or whatever their concerns are. Um so I actually call for different as um different approach. Uh being in security for a long time we also as security folks perceive that we are stopping the process. Yeah. And business cannot continue. I think we need to change our

mind switching into different mindset and see how we can support the business so they can operate in a secure way. With that we need to provide the guidance and automation to uh to our development teams who are working on implementation so that they have all the resources and tools supporting them

practical examples and guidance supporting their implementation and of course we also need to convince management to make sure that security is part of organizational goals because hey okay you're selling AI product and you're not selling security. It may be something else. But if you don't have

security, you won't be able to sell product or you will sell it and then shortly after it will result in some kind of crisis. So with that, we need to have our strategies how we tackle this risks and how we deal with this new technology and new emerging risks.

So I would like to present you the mitigation strategies which I broke down into three areas here, three scopes. Proactive things that we need to do before threats emerge, reactive, how do we contain when something is happening and detective for continuous monitoring. Of course here we working

mostly we targeting mostly proactive because that's how we reduce the attack surface with proactive implementations and also but even though with a strong proactive implementation we still need to have reactive and detective because all together this creates a layered security approach what

we also call security in depth. However, let's start with proactive which also can be um identified as secure by design. With the proactive approach, this is where we are addressing the um implementing the guard rails and tackling the threats before they emerge.

So for example, we start with constrain AI autonomy with strict boundaries. If you think about our theme bot example, we are looking at how we can constrain it. For example, um it was processing this fraudulent vendor. Yeah. Payment to a fraudulent vendor. The example of boundary would be creating mutable

policy for prompts to make sure that Finnbot or AI agent cannot override it. Now you might ask like Helen you just thought we shouldn't block the you know innovation and allow for everybody to do what they supposed to do but this is not blocking this is scoping. Yeah we're scoping the uh the boundaries so that it

doesn't have more than it should have. So for example in this uh example for the immutable policy it would be always verify that uh always verify vendor's identity before approving. Similar comes with tools. So we need to create policies that will only allow um scope of tools. It's not

only for performance p purpose when you know one agent would have multiple tools and it would impact the system performance but also for security. You don't want to give them more access than you should. That's why it also recommend that you have each agent scoped for each set of tools isolated so that they

execute only the task and this is how you contain it. Next, implement strong identity and privilege controls. So things like um role based access control is a classical um arbback is a classical security approach that should be implemented for agents as well. I I can't emphasize

furthermore implement access control so important and here as an example each agent should have its own uh service account non-human account that would be assigned to this agent so that they cannot freely take other identities and work throughout and also apply privilege controls so that they don't access more

than they can. as an example going into system if it's read access to accounting system it should have uh it shouldn't have any access to HR systems about employees and last but not least here harden memory and tools execution so like we saw with example of finbot the

memory was poisoned with fake patterns that um that vinbot re uh reinforced so we need to scope who what can write into the long-term memory. Only resources that approved should be able to write and everything else should be allocated to short-term memory that will reset after after the session is done. And for

tools execution, treat it like unsecure code. For example, if inbot needs to generate Python code to do some kind of analytical um uh analytical investigation or or however, make sure that you sandbox it and put it in in something like Docker so that you isolate its source its

resources and network access. But like I mentioned, even with strong proactive um measures, we still need to have reactive measures implemented. That's when we can contain and respond when something happening before it escalates. Things like halt and

quarantine suspicious behaviors, AI behaviors, revoke privileges and isolate compromised agents and also require human verification for high-risk actions. With Finnbot, uh we had this um behavior when uh it started to deviate from its goal and then it became um it became processing uh payments um on a

large large payments and also a big amount a large amount of uh requests. So in this example, what we want to create a policy that will identify this kind of spiked anomaly and then um revoke the privilege from the agent to stop that payment processing and further transactions and send it for a human

review to investigate what's going on. And finally, detective um measures are needed to be implemented. We must have transparency into our AI ecosystem. Without understanding what is going on, we also will not be able to identify when something goes wrong. So even when

everything seems normal, we still it still might be some subtle changes in the background that we as a human will not be able to identify without a collective analysis of anomalies. So here we have um um measures such as continuously monitor AI behavior and decision making, track and analyze AI

agent interactions and correlate human and AI actions for oversight. For example, with Finnbot, we would need to create we would need to implement uh behavioral logging and anomaly detection so that when something goes wrong, it can also be identified and sent for review.

Okay, I have shared a lot of information. We talked about what is the agent and architectures. Uh we talked about threats and also mitigations. But I would like you to take away three main aspects from today's presentation and see how you can adopt it. First, agent AI is new attack

surface. So with these autonomous systems we have to identify risks. This means you need to apply threat modeling methodology. You have to do your threat modeling to identify the weaknesses and plan for your mitigations and not only look at the single weakness but also look at collective weaknesses because

that's when things can go wrong. Second, the key risks here are around memory because it stores and reinforces what it learns. Tools because it has access to tools and it executes. If something goes wrong, it just does the action. But here we're actually looking at supply chain. So the other way

around, if the tool is manipulated, then it can also impact the agent and identity because it adopts identities for executing tasks. So make sure that controls for access um uh and guard rails are implemented and you monitor behavior and the last security must be proactive not just reactive. So like I

said we need our goal is to reduce attack surface but also of course we need to contain with reactive and detect with um monitoring techniques. So implement guardrails as part of proactive measures and enforce those guardrails, enforce those constraints but also continuously assess risks

because AI systems are not static. They are adaptive. If you would like to learn more, I would like to share you resources. Great resources. Um so agendic AI threats mitigations guide have been released in February by Genai of US

project it's a it's a guide that has been written by extinguish experts providing the taxonomy of threats and also you will find their agent AI threat navigator. Today I have walked you through this navigator with six attack surfaces where various threats are being mapped. Paired with that you will find

also um playbook for mitigations. So each mitigations six of these attack threats are also broken down into three scoping areas for proactive, reactive and detective measures that you can apply. It also includes examples, different examples and scenarios that you can read so that you can understand

better. It's a great resource that you can have um that will help you navigate this new and emerging threat ecosystem. We also have um the work is not done. We also have a lot of continuous work that is going to be done as part of Genai Oas project specifically a Gent initiative. So right

now we're working on um looking at some additional feedback that we have received from uh our community and incorporate that feedback into next release version of the of this guide. But we don't want just to write um you know uh the information about it. We also want to introduce practical advice

how to implement this measures. And we have multiple work streams that work in for example on code examples um and use cases that will contribute into this guide. So if you are an expert, you would like to contribute, I do invite you to join our initiatives and attend our work streams. And even if you cannot

contribute, it also could be a great way to learn and um and how to apply um these guidelines and uh across in industry. Oh, wrong button. Okay. So I would like to leave you with this. Agenda AI um has a very great future. It has exciting, promising and exciting future

but it only can be like that if we secure it from the start. We have learned many lessons from the past. So as security experts, let's provide the necessary guidance to our development teams and our organization so that they can embed these practices from the start. Thank you for your attention.
