# What is XSS? Cross-Site Scripting Explained Simply (With Real Examples)

Source: https://www.youtube.com/watch?v=cTJykfSLlkU

Oh my god, the attackers are at it again. This time they're invading cross-site scripting into our applications. And if you don't know what cross-site scripting is, don't worry. By the end of this video, you'll be an expert. My name is McKenzie and you're watching the Von Rollity Report.

>> [music] >> Cross-site scripting or XSS is a terrifying vulnerability. And that is because it's one of the rare vulnerabilities that can affect someone from them just clicking a link. Now, most of the time, if you just click a malicious link, you will then have to

perform an action. Maybe if you log in via a malicious link, it will send your credentials that you've used to log in to an attacker. Cross-site scripting is actually one of those rare vulnerabilities that you as the user or the victim don't need to do anything. All you need to do is click a link. But

that link may actually be legitimate to the site that you want to go to. So, let me explain cross-site scripting in a very, very basic, its most basic form. Let's say that you have a social media site. This social media site is for cats. And as part of the features of that social media site, you can leave a

comment. You can be like, "Oh my god, look at this fluffy cat. It's amazing." And that comment will stay on that page, meaning it's stored in a database. Every time someone else views that fluffy cat picture, they're going to see that comment. What if that comment wasn't a comment at

all and instead it was code? So, what can happen is if I'm malicious, instead of writing nice things about the cat in the comments, I'm going to embed code. Now, this code will probably be invisible. It means that you won't actually see it rendered. But what will happen is that gets stored

in the same database and it will be run every time someone visits that site. Now, what can that code do? It can do a lot of terrifying things. One of the main things an attacker will do in a cross-site scripting attack like this, it will be to try and steal the victims or the person that's visiting the site,

it would be trying to steal their session tokens. The session token is essentially the ultimate password. When you log into a site, it generates a session token, stores it on your machine, and allows you to go back to that site without having to log in. If an attacker steals it, then they can

impersonate you and bypass all other security measures like MFA. So, in cross-site scripting, you can steal this session token because the application is running the code, the application has access to the session token, so it's actually running it, and then it can send it to a command and

control server or a C2 server that the attacker owns. Now, on the cat social media page, this is bad, but probably not the end of the world. This could also be embedded in an email or a financial app, a banking app, anything like that. And this is in essence cross-site scripting. Does that mean

that this is what cross-site scripting looks all the time? No. There's various different versions of it. There's three main ones that we're going to touch on today. The first one is embedded cross-site scripting. I've just explained it. The next is reflective cross-site scripting,

and the last one is DOM, D O M, cross-site scripting. The embedded one is when we embed scripts into it. Reflective is when we add code to the end of something like a link. So, let's say we're going to the site catbook.com. At the end of that URL, we could add potentially a search query, right?

Fluffy cats. But, instead of putting in fluffy cats at the end of that URL, we put in some scripts. What will happen is the website will treat that the same as all other untrusted data. It's going to take that input and run it as code on your site. Immediately, the code that white hat hackers, good hackers, will

use to prove cross-site scripting will be something like to open up an alert box, right? It doesn't do any damage, but it just proves that the problem exists. But a real malicious payload would be trying to steal things like session IDs again, or trying to manipulate the user into going somewhere

else, doing some malicious activity. The last one, DOM cross-site scripting, looks almost identical. Same process. We have our URL, we have, let's say, a search query, or just some other kind of parameter that we can adjust in the URL, and we put in code in here. The difference between reflective cross-site

scripting and DOM cross-site scripting is whether or not a server is involved. In DOM cross-site scripting, it's rendered and executed directly in the browser. Now, I just want to quickly clarify a few things that you might have. So, we've looked at stored cross-site scripting, reflective, and

DOM. Does the user input always come from these methods? Meaning, does it always come from a comment field or user input field? Does it always come from a URL? The answer is no. It can vary depending on what type it is. With stored cross-site scripting, it can come from any way that you can inject

information into a database. That might be through an API, it may be through an URL, it could be through a form, it could be through uploads, it could be through something like a file name, right? You can put code in a file name. So, when you're uploading files, if that file name's not treated correctly, it

may run code. When it comes to reflective cross-site scripting, it can be in the URL, it can be in a form, it can be in various headers or your referrer header. And when it comes to DOM cross-site scripting, it can be in all of the things in reflective, but it can also be

inside things like cookies. So, there's lots of different ways where we can inject this information. Cross-site scripting actually happens quite a lot. And I mentioned earlier in the video that this can actually happen through email. Well, this exact scenario did actually happen. In October 2023, a

European cybersecurity company called ESET documented a Roundcube email servers. What makes it scary is that these email servers were actually used by a lot of government entities, making them a pretty huge target. All you had to do is simply view the email that would trigger a DOM-style

cross-site scripting vulnerability that would be able to exfiltrate other messages or other emails information within other emails. So, simply by opening an email, an attacker could exfiltrate and send various emails to their servers. Luckily, this was caught by security researchers. Now, there's no

guarantee with these things that a malicious actor didn't find it before and just never told anyone about it, but Roundcube did patch this. And if you want to have a look at this in more detail, there is a CVE number. This is a number we assign to vulnerabilities. That CVE number is available here. How

do we fix cross-site scripting? Well, it's kind of easy to talk about, but it depends, like everything, on all the frameworks, the languages, and everything they're using. But, let's talk about it broadly. How do we solve this? We solve it by explicitly telling our application, our server, our

browser, whatever, what is text and what can be treated as scripts or functions. Let me just give you a very simple example. Here we have an example of reflective cross-site scripting. Now, what's happening is we have our application and it's taking this parameter or this variable Q from our

URL. Now, we're not doing any escaping. We're also not parametizing it. We're not letting anyone know, "Hey, this is text. It's not meant to be code." So, our application will just treat it however it wants to be treated. So, it will run the code. So, if we did a payload like

this, what you can see here is we have these script tags at the end of our URL, it will then pop up an alert and we'll have a reflective cross-site scripting. The how we would solve this in JavaScript and in certain frameworks, it's like very easy. All we need to do is put curly brackets around our text.

This lets our application know that this shouldn't be treated as HTML. Now, this same process would work for various types of cross-site scripting wherever we have user inputted data as long as we're using the correct frameworks in JavaScript. Now, you might be thinking, "Well, I'm not using JavaScript, so this

isn't that helpful to me." There's various types of languages that you can deal with. What you need to understand is how do I parameterize my untrusted data? How do I make sure that my application is treating untrusted data, anything that can be manipulated, as text and not a function? Other areas

that you can do to try and solve this is by adding other additional defensive layers, something like escaping. Now, what escaping does is it takes dangerous characters. So, that might be a semicolon or it might be greater or less than signs, things that we use in code, and then escape them by rendering out

their value in something like a hex form. So, this means that we're forcing it to be treated like text. Now, this is a great additional step, but this in and of itself shouldn't be treated as kind of a guaranteed security impact. Attackers can get very creative. Now, I

don't have time to go into all of the various different languages and frameworks and how do we escape and how do we parameterize and how do we control cross-site scripting. What I can do is tell you what tools to use to find out if you're going to be impacted by this. The first one is going to be something

called SAST. This is great at finding these types of vulnerabilities. It's going to look at your code and find insecure coding patterns. The reason why SAST is so good is it happens early on, and this is a type of vulnerability that explicitly expresses itself in the code. So, SAST is great for this. DAST,

dynamic application security testing, is another tool that you can use. This will attack your application in a uniform way. It will have payloads. Those payloads will be things like cross-site scripting, and it will inject them into various API calls, get requests, URLs, and test if you are vulnerable to these.

Now, because we're in the future and we have to talk about AI, there's another tool that you can use called Indentic AI pen testing. This is a little bit more creative. Sometimes cross-site scripting vulnerabilities aren't quite straightforward, and that is because untrusted data may go through multiple

functions and workflows, headers may get passed through various different stages, and ultimately it ends up in a sink. That's when it gets turned into a function. A lot of the times SAST will not be good at finding these vulnerabilities because it's very complicated and SAST need to follow a

tree. Now, good SAST tools will do this, but Indentic AI pen testing is something that will have a much better job at doing this. It's just a little bit more expensive from a computational point of view. But, you may want to investigate that as well. Well, there we have it. That's all I

have for you today. Make sure you stay tuned for the next video. Well, the next video I'm going to talk about cross-site request forgery. That's what happens when cross-site scripting and SSRF come together and make a cute little malicious baby. So, stay tuned for that video coming up next.
