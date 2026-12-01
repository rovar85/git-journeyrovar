# What is SSRF? Server-Side Request Forgery Explained (With Real Attack Example)

Source: https://www.youtube.com/watch?v=-KSOFjNOOMw

Have you ever been at a party and everyone is standing around talking about serverside request forgery and you just didn't know what they meant? Well, fear not because you will be an SSRF expert by the end of this video. My name is McKenzie. That was a fairly lame introduction and you are watching the

vulnerability report by Aikido. Server side request forgery is essentially when an attacker convinces a server to attack its own network. How does that exactly happen? Well, we'll get into it. To explain SSRF, it can be quite simple, at least on the service. Let's say that you walk into a bank and

you're trying to access some sensitive files. When you approach, security guard tells you that you can't access them. So instead, you get your friend who happens to be an employee at that bank to go get the files for you. Because he's an employee, he can walk straight past a security guard and deliver you the

files. Make the bank a network, the security guard a firewall, and the employee a vulnerable application, and you have serverside request forgery. SSRF works in a very similar way to how all vulnerabilities start their life. They allow untrusted data or user manipulated data to be accepted. Well,

in this case, the user provided data is typically a URL. So, let's say that a server is making a request and the request should be that they're getting an image. So, behind the scenes there is a get request going on and it may look something like this. But if I can manipulate that get request, or in other

words, I could direct that server to fetch something else, then I can potentially get access to information that could be really sensitive. So if I change it to this, I could potentially be tricking the server into accessing its own admin dashboard. Instead of giving me a nice little image, I could

potentially get access to information that I shouldn't be allowed to. Before we continue, just do me a very quick favor. Like this video, subscribe to the channel. I'm doing a new series on vulnerabilities where every single week I'm doing a topic into a different vulnerability. We've done path

traversal, we've done IDOR, and we're going to do a whole lot more. They're going to be awesome. So, make sure you subscribe to the channel to check them out. I really appreciate it. All right, back to the video. One of the main things that an attacker will be after in conducting a SSRF attack will be trying

to gain credentials. So again, we can use that same example of a get request that's meant to be fetching an image, but I'm able to manipulate that URL of the image, and instead the server actually gets metadata from the cloud account. So cloud infrastructure has a whole bunch of information within it.

Now, some of that is credentials because the cloud account needs access to these credentials, but a human or an attacker should never be able to have access to them. But if the server requests metadata, it may have those credentials inside it. So if we actually look at some code on the server side, here's a

simple Python script that maybe the server's looking like. And essentially what it's doing is this fetch URL, it's just blindly fetching whatever URL that we supply it. There's no additional checks of where this data actually come from and what it should look like. So we're just going to follow out these

instructions kind of blindly. You may be thinking to yourself, gee, this sounds awfully similar to things like SQL injection, cross-sight scripting, and command injection. Well, they're all kind of closely related. Basically, they're all about when a server just trusts manipulated data. There's been a

lot of really big breaches because of this. A big one and a predominant one happened in 2019, and it was with Capital One. The attacker was probing Capital 1's infrastructure and found that they were using a WTF, a web application firewall. If you don't know what that is, I have actually a video

for that. There's a link here. So, there was an internal AWS endpoint at this address. And it provided information about credentials. It basically parsed credentials to different services. They hijacked this using a SSRF vulnerability and they were able to craft a payload, delivered a payload so that the W

actually collected information, metadata from an internal service. I won't show you the actual payload, but it would have looked a little bit like this. And this is all that you need to be able to trick a server into accepting it. Data that it retrieved was temporary AWS credentials. The attacker used that to

access an AWS S3 bucket. There was 100 million customer credit applications. These can have lots of sensitive data in them. There was social security numbers both for America and Canada exposed. Tens of thousands of bank accounts exposed. So this was a very bad breach and customers had to get compensated. It

cost Capital One an astronomically large amount of money. I think the exact number, and you can quote me on this, was 12 cazillion dollars. Obviously, don't quote me. That's a madeup number, but it was big, right? You get it. So, we got this file. We can understand it. There's a server, and we're given that

server information for it to fetch things that we shouldn't have access to. But how does this actually happen, right? We'll we'll get into that. I'm first just going to show you some simple backend code here. And all this is doing is we have this URL here that we're defining. We have this line here, this p

and then we're just like kind of getting the URL. So I just want you to imagine that this URL part is just userdefined. You're probably thinking, yeah, but why would I let a user define a URL? Well, you don't mean to. So let's say that your site is kind of doing a function. And these functions could be generate a

PDF from this, create a preview of this link, or fetch an avatar from this area. So basically your front-end website is saying and communicating with your server saying, "Hey, I need this information, right? Here's a URL that you can go get it from." The website that you see in your browser, this is

just a random way to be able to interact with a site. Right? There's a whole bunch of interactions going behind the scenes and you can fake those. Just make a get request to the server. There's plenty of ways to be able to do this. the server is expecting to say, I'm going to get some information to fetch

an image, an avatar from something, but instead we've been able to send it a malicious request. Now, because the server is making the request, it has access to things that are kind of behind the firewall or kind of on the network. So, if you imagine the attacker is making a request to your computer,

right, you have a server on your computer. Now that server can interact with all the files on your computer whereas before it couldn't. So it has access to local host internal IPs and lots of things like metadata and everything that we will talk about bit more on. So let's just say that the the

request that the server is expecting is looking like this. But instead the attacker sends this, right? If the server doesn't know how to handle the difference or it's just kind of doing whatever it's told, then it's just going to do whatever it's told. Believe it or not, and just do the malicious thing

that you want it to. It's kind of cool, but it's very dangerous. So, how do we actually fix this? Well, in most cases, this is actually pretty simple. If you're getting an image from a specific service, then only allow that specific service. Don't allow the attacker to input the URL. And so, this may just

mean that you have multiple different systems. Where SSRF often comes into play is that you have an overprivileged back-end server or system that's trying to do too many things. So instead of creating multiple services that do one specific thing, you kind of have a master service that you're using and

then you're passing it too much information. Now of course in this scenario you can just say that hey here are the five things that you're allowed to do you know or here are the five URLs here's the two IP addresses or whatever it is these are the only things that you're allowed to do. When we talk about

this credentials and secrets, they're always the weak link, right? So, we can actually change how we deal with metadata or how we deal with credentials and how we authenticate in our chain layer so that we don't have to leak our metadata credential keys. For example, if you're using AWS and you are

authenticating with IMDSV2 and you are requiring a token, then you it's much less likely that your metadata will leak a credential for you. Now, there are other few things to do. you make sure your firewalls are configured correctly. You know, lease privileges, we've talked about that. Only allowing

HTTP and HTTPS requests. Just restrict it as much as possible. The best scenario is just you have an allow list. It can do a very restricted thing. It can only do that thing if an attacker is able to hijack it. Then there's not much use to them. Well, there we have it. That was serverside request forgery. I'm

doing a new vulnerability every single week. I don't know what next week's vulnerability is because I haven't recorded it yet, but it'll be awesome. I promise you. So, make sure you like this video, subscribe to the channel to find out about next week's video.
