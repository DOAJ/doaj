---
layout: sidenav
title: Accessibility statement for doaj.org
toc: true
sticky_sidenav: true
featuremap: ~~Accessibility:Fragment~~

---

This accessibility statement applies to [doaj.org](https://doaj.org) exclusively. Its subdomain [blog.doaj.org](https://blog.doaj.org) is a WordPress site and **is not covered by this statement**.

This website is run by DOAJ on behalf of DOAJ Fonden, a non-proft foundation, registered in Denmark. We want as many people as possible to be able to use this website. For example, that means you should be able to:

- Change colours, contrast levels and fonts.
- Zoom in up to 300% without the text spilling off the screen.
- Navigate most of the website using just a keyboard.
- Navigate most of the website using speech recognition software.
- Listen to most of the website using a screen reader (including the most recent versions of JAWS, NVDA and VoiceOver).
- We’ve also made the website text as simple as possible to understand, following guidelines laid out by [PlainLanguage.gov](https://www.plainlanguage.gov) and [PlainEnglish.co.uk](https://www.plainenglish.co.uk).

[AbilityNet](https://abilitynet.org.uk/) has advice on making your device easier to use if you have a disability.

## How accessible is this website?

We know some parts of this website may not be fully accessible:

- The Publisher, Editor, and Admin dashboards (accessible via log-in only) are not responsive and accessible.
- You cannot use the journal or article search function with JavaScript disabled.
  - However, if you are using a device that renders JavaScript, the HTML output will be accessible.
- You cannot modify the line height or spacing of the text.

We have recently fixed:

- Font-size zooming via browser settings.
- Added alt text to the 'Skip to main content' button
- Made sure all navbars are accessible for keyboard-only users
- Radio buttons in the application form are now focusable
- Search facets are configured for screenreaders to indicate their state
- All pages have a "Skip Links" button so the user can jump to the main content
- In search results, the facets are operable with a keyboard
- Removed ReCAPTCHA from our login process
- Radio buttons on search (and throughout the website) are now focusable

Fixes that are in progress after a review of the changes laid out in WCAG 2.2:

- on our forms, start using 'aria-describedby' for hint/help text


We are continuing to update this document as we find and fix accessibility issues.

## VPAT Accessibility Conformance Report

A [VPAT statement for this website](https://docs.google.com/document/d/1oJOBP7cGNMzq7x2SXyVuAtgwoL2at9t5zlNBUY73mzA/edit?usp=sharing) is available.

## Americans with Disabilities Act (ADA) Title II information

DOAJ has a plan in place for DOAJ's public site to be fully compliant with the [United States Department of Justice’s final rule updating its regulations for Title II of the Americans with Disabilities Act (ADA)](https://www.ada.gov/resources/2024-03-08-web-rule/). DOAJ's public site will be fully WCAG 2.2 AA compliant (above the statutory requirement of WCAG 2.1 AA) by the end of 2027. All current instances of noncompliance with WCAG 2.2 AA are documented in a [VPAT](https://docs.google.com/document/d/1oJOBP7cGNMzq7x2SXyVuAtgwoL2at9t5zlNBUY73mzA/edit?usp=sharing). 

## Feedback and contact information

If you need information on this website in a different format like accessible PDF, large print, easy read, audio recording or braille:

- **Email** [helpdesk@doaj.org](mailto:helpdesk@doaj.org)  

We'll consider your request and reply in 5 working days. Unfortunately, DOAJ doesn't have an organisational telephone number. 

## Reporting accessibility problems with this website

We’re always looking to improve the accessibility of this website. If you find any problems not listed on this page or think we're not meeting accessibility requirements, you can submit a [GitHub issue](https://github.com/DOAJ/doaj/issues/new/choose) or email our Helpdesk: [helpdesk@doaj.org](mailto:helpdesk@doaj.org)

## Enforcement procedure

The Equality and Human Rights Commission (EHRC) is responsible for enforcing the Public Sector Bodies (Websites and Mobile Applications) (No. 2) Accessibility Regulations 2018 (the 'accessibility regulations'). If you're unhappy with how we respond to your complaint, contact the Equality Advisory and Support Service (EASS).

---

## Technical information about this website's accessibility

DOAJ is committed to making its website accessible per the Public Sector Bodies (Websites and Mobile Applications) (No. 2) Accessibility Regulations 2018.

### Compliance status

This website is partially compliant with the [Web Content Accessibility Guidelines version 2.2 AA standard](https://www.w3.org/TR/WCAG22/), subject to the non-compliances listed below.

## Non-accessible content

The content listed below is non-accessible for the following reasons.

### Non-compliance with the accessibility regulations

- Some images may not have a text alternative, so people using a screen reader cannot access the information. This fails WCAG 2.1 Success Criterion 1.1.1 (Non-text content).
- Some form fields may be missing a label identifying the purpose of their corresponding field. This fails WCAG Success Criterion 1.3.5 (Identify Input Purpose).
- We make users solve, recall, or transcribe something to log in. This fails WCAG Success Criterion 3.3.8 (Accessible Authentication)
- We use ReCAPTCHA. This fails WCAG Success Criterion 3.3.8 (Accessible Authentication)

### Disproportionate burden

- Navigation and accessing information: it's not always possible to change the device orientation from horizontal to vertical without making it more difficult to view the content. This fails WCAG Success Criterion 1.3.4 (Orientation).
- Navigation and accessing information: there's no way to skip the repeated content in the page header (for example, a 'skip to main content' option).

### Preparation of this accessibility statement

This statement was prepared on **28 May 2020**. It was last reviewed on **06 September 2024** with the WCAG 2.2 accessibility guidelines.

This website was last tested on **14 April 2025**. An independent organisation, Torchbox, did the testing for us and helped us write the VPAT.

## Changes to this document 

All changes can be viewed on the [GitHub commit history](https://github.com/DOAJ/doaj/commits/static_pages/cms/pages/legal/accessibility.md) for this page. 
