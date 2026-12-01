# The Ultimate Guide to Software Supply Chain Attacks

Source: https://www.youtube.com/watch?v=pE_Fuj75NNA

Right now, one of the biggest threat that we're facing are software supply chain attacks. This is where malicious actors will infiltrate your supply chain, potentially through an open-source project or a tool that you're using, turn it malicious or exploit a vulnerability within it,

[music] and then be able to attack you and potentially thousands if not millions of victims at the same time. We've seen this happen in real life. GitHub had their source code leaked due to a supply chain compromised. Massive amounts of companies have been compromised. We've seen security tools

get caught up in supply chain attacks. Tools like Trivy or companies like Checkmarks, [music] and it seems to be never ending right now. So, in this video, I wanted to make the ultimate most comprehensive guide that I could to supply chain attacks without me waffling too much. And I want to explain how it

happens, how they infiltrate your supply chain, and what you can actually do about it to help strengthen your software supply chain. >> [music] >> Now, typically in the vulnerability report series, I try and make 10-minute videos that explain one particular type

of vulnerability. I've decided to go a little bit deeper into this one because I think that it's relevant. But what I want to do first is I want to give you upfront a very concrete thing you can do if you just want to know how can I protect myself against these supply chain attacks.

What's one thing that I can do? Well, I'll tell you something right up front. Most malware driven supply chain attacks only last for an average of 2 and 1/2 hours. What that means is that if you don't install a compromised version within that time frame, then you won't be impacted by that campaign. So what

can you do? If you enforce by policy a cool down period when updating dependencies of 24 to 48 hours, then this will typically mean that 99.9% of all these malware driven attacks that we're seeing won't impact you. The key is that this has to be enforced by every single person in your company. But if

you want one concrete thing that you can do, that is it. Let's get into this video. Here's how I want to structure it. I'm going to start off by quickly explaining the open-source supply chain and the build process supply chain that we have in software right now. I then want to talk about all the ways that

thread actors try and compromise that. We'll discuss poisoning packages. We'll discuss typo squatting, dependency confusion, and we'll also discuss exploiting known vulnerabilities. Then we're going to discuss some of the tools and techniques that we can use to actually prevent supply chain attacks.

And of course along the way we will discuss various different real life examples where this has happened. Okay, let's get into it. So let's start by understanding the open-source software supply chain. One key fact that you need to know is that 70 to 90% of the code that makes your application do things

isn't written by you. Not written by clawed code. It's delivered to you by opensource software. So let's say that you're building an application and you want to know what type of machine and operating system are people viewing your app in. Now you could write a whole bunch of code to do that or you could

use a tool that someone else has done. In this case, a good tool would be UA parser. It parses information about what your user is viewing your application on. The same can be true for multiple things. If you want to interact with a database, if you want to try and connect with back-end services, you can even use

them for really complex things like if you have a cryptocurrency exchange and you want to connect to a cryptocurrency ledger, you can use a tool for that. So, we can be doing things simple things, maybe even building nice and prettyl looking graphs or very very complex things. These all have open- source

components that help us. And this is true if we're writing the code ourselves or using various AI tools. What will happen is we will have various projects that we will use. In this example, I'm going to use node and javascript because it's the easiest ecosystem to explain. But the same is true for all languages

and frameworks just in various different ways. So in my node javascript project, I'm going to look on a package registry. This is npm. Now this is where we can package up all our open source tools and we can choose which tools that we want. And there will be a file in your node project called package.json.

And this will have the various tools that we will use. And maybe there'll be five or 10 or maybe even 12 or 20 of these tools. Doesn't really matter. There'll be a number of them. Now the important thing is that we've selected these to tools or potentially AI had selected them for us if we're vioding.

But these tools we know about. We could go to npm. We can view them. We can see how many stars, versions, downloads they get. The problem is that these open source tools use open- source tools, right? And now we get into the world of transitive dependencies. Transitive dependencies make up way more

dependencies than you think. In fact, if you want to have an idea of how many dependencies you have, when you compile your application, there will be another file in there called the package lock.json file. And this will be tens of thousands of lines long. What is this? Well, this is actually all of the

packages that you're using, not just the ones that you've selected, the ones that the ones you've selected have inside them. And this typically goes about 30 layers deep. So even if we just got one package in here, we're probably going to have about 30 open source dependencies that we're going to be using. That's not

a exact science. It's just a rough estimate. And this is what makes the open source supply chain so difficult to understand is that there's so many packages that we rely on. Now what can happen is if one of these packages has a vulnerability within it or has malware inside it, it can infect your

application even if you don't know that you're using it. The other components that we also need to be aware of is our build process supply chain. So this will include everything from the IDE, the text editor that you're using to write code or the AI tools that you're using. It will include things like the

extensions that you have. So let's say you're using VS code or cursor then you will have extensions. Maybe they help you with security or help you review code. These are part of your supply chain. That one's actually really important right now. Also things like in your build process if you're using a

CI/CD pipeline like GitHub actions, your actions workflows are part of your build process. This will also be important. So the overall supply chain is more than just open source. But for this conversation, what's going to be most relevant to us is this open- source component. But we are going to touch on

the other things as well. All right. So what I think I might do is just explain a supply chain attack as it happened quite a large one. And I think that will make sense for a lot of the components and how these types of attacks happen and then we'll break down a little bit more about the different types of

attacks. So we're going to continue in the example of JavaScript and Node. The package registry that you would typically use would be npm. Now, basically this means that when you spin up your node project, it's going to download uh and install the various dependencies that you need from npm

directly, right? And the command to do that is typically something like npm installer, npmi. And that's going to first pull from your package.json file and then it's going to create that package log.json file when it's kind of downloading everything on npm. There's a very prolific maintainer called Josh

Dun. Now Josh maintains huge amount of projects and in total the number of times his projects are downloaded every single week is over two and a half billion and he maintains some very popular packages like anc styles chalk and debug. If you're using node you're using at least one of these packages.

They're what we call foundational packages particularly debug. Now unfortunately Josh uh got fished. He got sent an email that looked like it was from npm but it wasn't. Now, I've actually did a podcast with Josh. Uh, we explained the whole thing, how this all unfolded. So, if you want to watch that,

I'll put it up somewhere here or here. But Josh got fished. We love Josh. He's awesome. Mistakes happen. The threat actors that fished Josh were most likely North Korean state sponsored actors. Things like Lazarus Group. We know this because of how the behavior of the malware that they put in, but they

compromised multiple packages. Lots of these packages had hundreds of millions of downloads every single week. What is important is if you had installed these packages during the window the malware was active, you would have that malware running on your application or in your machine or in various different places.

So, how long did this whole attack last? Now, at the start of the video, I said that these attacks don't actually last that long. That's because there's lots of researchers trying to find it and they will typically get taken down pretty quickly. In this case, it lasted 4 and a half hours. So, researchers at

Aikido actually found this. We notified Josh within 30 minutes. It was quite hard to get a hold of him, but in 30 minutes, we did. And then four and a half hours later, Josh had regained control of his npm account and the malware was gone. We know from researchers at Whiz how quickly this

malware actually spread in that 4 and a half hours. It actually spread into 10% of cloud accounts according to whiz. So just in that small window of time, that's the spread that you get of such a big uh package. And 99% of accounts had some kind of exposure to these packages. So this is kind of how quickly these

things can absolutely spiral out of control. So this is probably the scariest type of malware attack that we face right now. It's called it's dependency poisoning or account takeovers. They typically start at fishing but they can be in various different ways. There's a very famous

one called XCutillis. Uh this is part of kind of Linux. Xutilis was a compression tool within Linux. It was being maintained by a guy in Sweden. someone actually uh started helping with that maintenance. You'd think that that's nice. And then this whole pressure campaign got got kind of placed on the

core maintainer until eventually he gave it away to this other person who was helping him maintain it. That other person whom he never had met was actually a bad actor and they compromised his package and poisoned it. That's another way of poisoning it can happen. Not just kind of fishing

campaigns. Another very popular way to compromise a package, although some changes have made this a little bit more difficult, would be if you are able to steal the credentials that allow you to publish to npm. So maybe you don't take over someone's entire account, but you have an access key that allows you to

publish uh new packages and then you publish a malicious version of a package. So these are typical ways of accounters. This isn't the only type of supply chain attack. There's also something called typos squatting. Typos squatting is basically when you create a small spelling mistake in it. So for

example, there's a package called CCXT. Someone misspelled it and spelled CCTX and this was a cryptocurrency library and essentially hoping that people would make a mistake. There's a slightly updated version of this that's related to AI called slop squatting or hallucination squatting. And this is

basically when you rely on the fact that AI models actually hallucinate packages. I can actually show you what Hallucination Squadron looks like. So here I've asked Chat GBT. I said, "Hey, what would some good packages to connect my node project to an Orient database?" And it's given me a whole bunch of

packages from npm that it thinks would be really good. The problem is is that it's given me five packages and four of them don't exist. So you can actually see when I try and install these, I get a 404 error. Now what a threat actor can do is similar to typo squatting actually create these packages and then have the

AI model basically advertise your malicious package for you. There's some great research by Lassu security that discovered that anywhere now depending on the model between 20 to 70% of these packages were hallucinated. That number has gone down a lot since that research done. But has it gone down because bad

actors are creating the malicious packages or the models are getting better? We actually don't know because all we can do is just see that now a package exists. So, it's a bit of a scary thought, but that's definitely a way that thread actors are leveraging this and we've seen this out in the wild

as well. Another way that bad actors try and get malware onto your supply chain is something called dependency confusion. This is more a targeted campaign rather than kind of uh a like a total compromise. But typically what this means is that you have public registries and private registries. So

there's npm that's public and maybe you're using your own version of that that's actually private private registry. When you configure your project if your intention is to get it from the private registry but you don't explicitly say that your project will first try and pull it from a public

registry. Now if someone creates a package with the exact same name then it will pull the public version not the private version. Now typically how this works is if that if you have a long complex internal package name for a specific system Aikido super secret package one and I create Aikido super

secret package one on a public registry then it will confuse them and pull my version from the public registry which is malicious and not your version. So this is another way that thread actors can try and target and put malware in the supply chain. So lots of different things at the moment. And the one that's

in the news is the account compromises because these have the biggest impact. So these are the various ways that threat actors will try and compromise the supply chain by injecting malware in into it. Now how do we actually discover and find this malware? Well, here's actually quite tricky. Remember I said

multiple times about the short time that these actually live. There used to be a classification of tool called SCA, software composition analysis. I have a whole video on that if you want to know more about it. And this is basically looking at your project and all the packages that you have and the versions

that you have and whether or not any of these have reported malware or vulnerabilities within it. Now the problem is that this doesn't really work anymore particularly for malware. That is because the databases of which we store this knowledge typically take around about 3 months to

to update. That's the average time from when a vulnerability is reported to when we actually get a CVE number, common vulnerabilities and exposure. So what happens is a researcher discovers a vulnerability or malware. They report it to databases like the National Vulnerability Database, the NVD that is

looked at by humans who evaluate that. They score it. They score it based on how severe the vulnerability or malware is and how exploitable it is. We get that score and then that process takes up to three months or typically average of three months. Now, if we look at the chalk debug example, that whole process

was over in four hours. So, how long did it take before we got a CVE number for that? So, we published our report September 8th. It was September 15th as you can see that we actually got the CVE for that. 7 days later, the attack was long gone. And you know, if you're finding it at this, you've had malware

operating in your system for seven days. There's probably not much of a system left to be honest. So, that doesn't work. So instead what we have is a whole bunch of databases which are updated in real time. Um like one that we have is Aikido Intel and we will typically find malware within a few minutes and then

publish it on this database. I'll talk a little bit more later on about how we can utilize those databases um a lot better. I want to move on to where these tools actually are useful, the FDA tools, and that's with known vulnerabilities. But this is also becoming problematic. So the most famous

known vulnerability in the world came out in 2021 in December and it was called log 4j. That's the package name. The exploit was called log for shell. Log forj is a fundamental kind of project open source project that pretty much existed in everything. It was a Java application, but it didn't matter

if your application was Java or not, because this thing was so widespread that something in your application would have been using this, whether or not it was the cloud infrastructure, whether or not it was somehow your databases or other tools that your application relied on somewhere. Something was using this

tool. And there was a massive vulnerability. It was actually discovered through Minecraft of all places. Wild. Uh, but there's a massive vulnerability that allowed for remote code execution. So, I'm a thread actor. I could exploit this tool that was pretty much in everything and then gain

remote code execution in your application. Worst case scenario ever. So what will typically happen is we know about these vulnerabilities uh and then we can kind of update our system. So with malware you don't want to update right or you don't want to update quickly because then there could be

malware but with vulnerabilities you want to update. So you have a catch 22 here. That's where these SCA tools are important because here we can actually look through our project, find vulnerabilities, um, and then patch to a regular version. So, we want a combination of identifying

malware so we're not upgrading and also making sure that we're upgrading against vulnerabilities. Typically, this isn't an absolute panic mode because these vulnerabilities will often be quite severe but need to have additional change vulnerability. So typically you have some time in the sense that you

don't need to immediately do it or upgrade it as if it was kind of if you had malware then you would immediately need to get rid of it. There are some new threats when it comes to vulnerabilities thanks to AI. The first threat is that the time it takes to build a working exploit has gone down

from multiple weeks to almost zero time. So an a vulnerability will be published. It will typically be published when a fix is available. But what a thread actor can do is monitor these database, find something interesting in a popular package, create a working exploit for it using AI. AI is very good at this

unfortunately and then now they have a working exploit. So whereas we did have longer time in the past, now it's becoming more and more important that we update and patch our systems regularly. There's another threat of these vulnerable dependencies that we have and that is that as I said before the time

when a vulnerability is discovered to when it's in a database is typically around 3 months and when that database entry is made it will be made at the same time a patch is available. So let's say something was discovered in January. Well, in April a database entry will be made because in April, you know, a fix

is available for that. Attackers are doing something very sneaky uh at the moment to exploit something before it's public knowledge. And this is something that we're also doing uh at Aikido. And you can see this on our Intel database is you can monitor the change logs of open-source projects.

Now, this is when the project say that hey, they've fixed something. So, maybe you they've fixed a cross-sight scripting vulnerability, but it's not public knowledge that there's a cross-sight scripting vulnerability yet. So, people aren't in a panic to update. Well, unfortunately, you combine this

and attackers can monitor these change logs with LLMs because they're very good at ingesting lots and lots of data and then discover when a a vulnerability has been fixed, but a CVE doesn't exist. And what that means is although that vulnerability has been fixed, most applications won't be using the fixed

version. Most applications will be using the vulnerable version. So an attacker can now exploit it. So in this case using those SCA tools is very very important. But we also have discovered that a huge number of vulnerabilities more than 50% that are actually fixed from change logs aren't actually ever

reported. This is called shadow patching and it's basically when you're a maintainer of an open source project, let's say you find a cross-sight scripting vulnerability, you fix it and you just don't tell anyone. And that means that people don't update as urgently. And so if you want to have a

know what some actual numbers around this is, we monitor 5 million projects and their change logs. We've found just over 4 and a half thousand vulnerabilities that didn't have a CVE number to them. only 32% of the vulnerabilities that we discovered ever got a CVE number attached to it. So 67%

were never actually reported. So this is also very scary. And so this way again attackers can monitor these change logs. So what people are putting in of how they update their packages, discover vulnerabilities that have been fixed but no one knows about. Now, we've made our Intel database public to try and solve

some of this problem. So, if you're worried, you can also look at the Aikido Intel database to see uh if any of your packages have vulnerabilities in it. So, lots of scary stuff going on in there. So, I think I'll leave there the open-source component uh part of this. Now, I kind of need to mention this. I

don't know. I wasn't sure how to fit this in, but see as we're talking about SCA tools, probably the most famous open source SCA tool is called Trivy. Trivy was actually compromised in a supply chain attack and malware infected in Trivy in this case was in the GitHub actions of people using Trivy. This is a

real nightmare. So a tool that's designed to help your supply chain was actually what was delivering it malware. This is the nightmare of which we live in right now. So, I'm going to transition away from open-source packages and actually talk about the trivia breach and how this happened

because it talks about another component of your supply chain. That is our CI/CD pipeline. So, if you're using GitHub, you're probably using things like GitHub action. Now, you can build an action for anything. It's just a script that runs at an event. So, you can build an action for example to scan your project for

vulnerable dependencies. Now, maybe you would use Trivy to do this. Well, unfortunately, what attackers were able to do is compromise that GitHub action. Just like how you can pull in packages, you can actually pull in various different actions. And just like how packages have version numbers, these

actions have version numbers. Now, what the trivia action compromise did was it stole credentials when this action was being run. So, in a CI/CD pipeline, that's the environment where you're testing your application. it actually has access to secrets and these API keys, passwords, credentials, those

types of things as environment variables. Now, this is safe unless you get malware inside of that environment is able to dump them out. And so, that is actually what is happening. Now, in this case, there's something really annoying about GitHub actions and that's called mutable tags. Now, if I have

version one of a package that's not malicious and I create version two that is malicious, I can't make version one malicious. I can only go forward. I can create different versions. Doesn't need to be in order. I can create wacky version numbers, but I can't compromise a previous version. I can't go back in

time and say I want to make version one malicious so everyone using that version is compromised. GitHub actions you can you can change the tag. So let's say you're using a tag of version 1.12 and version 1.13 comes out you can actually make version 1.12 malicious. You can go you can kind of change the

relationship. The way to solve this is to use something called char. So, it's basically saying I'm not attaching myself to a tag or to a version. Think about it like that. I'm attaching myself to a hash, a signature of an actual uh GitHub workflow. It's a little bit confusing that it's stupid. GitHub are

changing their policies of mutable tags. So, hopefully this won't be a problem. But this is how Trivy was compromised. And this was bad because, you know, you didn't need to upgrade your version. They backdated it so that everyone was just vulnerable, which is a a terrifying thought. and it was very very bad. So

that's another area of the of the supply chain. And there's one more area. I'm only going to briefly talk about it and that is kind of extensions. So things like your VS code extensions uh or your cursor extensions. So in your IDE you have these helpers. So for example, there's an Aikido security extension

where it's going to help you write code securely or identify vulnerabilities. It will do things like check your dependencies inside your IDE. So this is kind of immediate. What can happen is that these extensions actually get compromised and in the same way that malware is put on uh open source

packages, malware can be put on these extensions. So what's an example of this? Well, there was an extension called NX console. Now NX doesn't matter what the project does. NX is a bit of a problematic one. Last year, NX 2025, NX was compromised on npm. This year 2026, NX was compromised on the VS Code

marketplace. good fun. What happened was this uh extension stole secrets from a developer machine. So on your machine, if you're a developer, you're probably going to have access to a lot of API keys and credentials. This extension now had the job of finding those uh ext those credentials and sending them back

to the attacker. One of the developers that installed the malicious VS code extension of NX console within the few hour time frame that it was available appears to have worked for GitHub and that developer or person or system had access to all of GitHub's repositories and then that gave the attackers in this

case it was a threat group called team PCP that gave them access to all of those repositories and they were then leaked out. So that is how these threat actors are trying to compromise uh systems. Now I want to do one more section before we get into the kind of uh how we actually start to solve solve

this with tools and that is like what are the attackers actually after. So the attacks have changed in the last couple of years. It used to be that attackers were targeting cloud accounts or systems right they're trying to compromise this dependency that your application uses so that I can hack your application.

attackers have kind of figured out that there's an easy way to do this and that is that they want to attack the developer's machine, their personal machine. And that is because well, I can control policies on my cloud account. I can say that I'm not going to upgrade a dependency that's less than 48 hours

old. Great policy to have. You control that. You can prevent malware from getting on onto that. However, you may have 200 developers working for you, all of which need to update their own dependencies. they may not have that same policy and you only need one developer to be compromised. So this is

the new attack path that uh thread actors are actually doing and what they're trying to do is steal credentials typically. Now sometimes like in the debug example they're trying to steal cryptocurrency but a lot of time they're trying to use the credentials because if they have the

access to the credentials then they can access the cloud accounts or they can access infrastructure networks they can rant they can even just sell those credentials. So that's typically what the attackers are after in in the modern era. So it's changed a little bit and it's understandable. One of the reasons

why this is particularly scary for developers is because of a mechanism that you can have in an MPM package called a postinstall script. And basically what it means is when you install a package, that package isn't really doing anything until your application calls upon it, right? And

until your application is running. But with a post install script, it means that it can immediately run a script which is often where they put malware on that developer's machine. This makes it particularly terrifying because it can happen immediately uh like that. All right, lots of fun things to talk about

in [laughter] this video. So, how do we actually solve this? Well, we've talked about SCA. I have a whole video on SEA tools and exactly how they work as well. Uh, and we've talked about having a cooling off period, but how do you enforce enforce that and how do you actually detect malware? Well, there's

some cool open source projects. So there's one by Aikido called Aikido safe chain open source project and it essentially installs as a wrapper around how you install projects. So typically what you would do is you do npm install it would pull these packages automatically uh and then they would

run. What safe chain does is it kind of uh installs as a secret layer where you still just write npm install but instead of pulling them directly from uh npm it actually does a check first to see if any of the packages it's pulling are malicious. And this is great because it fits into the the workflow. And here's

something that's amazing about uh safe chain is that this is how you can enforce a minimum package age. So you can actually enforce a minimum package age of 488 hours. Now these can be bypassed as this hilarious kind of uh screenshot going around of claude code that was having trouble installing a

package because it didn't meet the minimum age requirement. So then it it figured out a workound around that. So that's a little bit terrifying. Anyway, but you can have this installed on all your developers machines on your machine and it just know that it will catch malware and you don't even need to go

outside of the process. And you can even install this in places you know like in your CI/CD pipeline if it's uh pulling in packages for various reasons or in your application you can have this everywhere uh that you do it. So that's one great system. The problem with it though is that this is a great thing

that you can do individually. Hard to enforce this across an entire organization because developers may be using their own personal machines or they may not install this or whatever it is. They may bypass it. There's another type of system that's really great called device protection, developer

device protection. Now, this is fairly new. If you're familiar with an EDR, this is something like Crowd Strike or or these types of tools where it sits as a layer and you can see there's viruses being installed or malware being delivered to a developer's machine. Now this these typically don't work when it

comes to packages uh and dependencies and VS code extensions because malicious behavior looks very similar to normal behavior in this sense but developer device protection is essentially it will look for all of these little packages all of the extensions things like Chrome extensions even and be able to block

them block them like if a developer tries to install this and this is great because you can roll this out on an organizationwide level. So this is a practical way that you can actually start preventing these supply chain attacks. So you can check out Aikido's developer device protection or use your

open source version safe chain. You can also check out Aikido's uh malware database or our vulnerability database. And I think that's kind of it. I think I've come to the end of the video. I know this one has been longer than I typically [music] like to do, but because of all the supply chain attacks

that have actually happened, I wanted to go deeper. All right, thanks everyone. I'll see you on the next video.
