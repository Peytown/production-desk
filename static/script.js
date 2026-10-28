/*
    Sample projects displayed in the landing-page preview.

    Later, this information could come from the database.
    For now, these objects demonstrate how Production Desk
    can organize several different video projects.
*/
const sampleProjects = [
    {
        title: "Why We Remember Stories",
        status: "Writing",
        progress: 60,
        research: "8 notes and 5 sources saved",
        script: "3 of 5 sections completed"
    },
    {
        title: "How Horror Games Build Tension",
        status: "Researching",
        progress: 35,
        research: "12 notes and 7 sources saved",
        script: "1 of 6 sections completed"
    },
    {
        title: "Why the NBA Looks Completely Different Today",
        status: "Editing",
        progress: 82,
        research: "15 notes and 9 sources saved",
        script: "6 of 6 sections completed"
    },
    {
        title: "A History of Internet Mysteries",
        status: "Planning",
        progress: 15,
        research: "4 notes and 3 sources saved",
        script: "0 of 5 sections completed"
    }
];

/*
    Wait until the HTML page has loaded before looking
    for and updating its elements.
*/
document.addEventListener("DOMContentLoaded", () => {
    /*
        Remember which project appeared previously so the
        next refresh always displays a different project.

        sessionStorage keeps the value while this browser
        tab remains open.
    */
    const previousIndex = Number(
        sessionStorage.getItem("previousProjectIndex")
    );

    let projectIndex;

    /*
        Continue selecting a random project until it differs
        from the one displayed on the previous page load.
    */
    do {
        projectIndex = Math.floor(
            Math.random() * sampleProjects.length
        );
    } while (
        sampleProjects.length > 1 &&
        projectIndex === previousIndex
    );

    sessionStorage.setItem(
        "previousProjectIndex",
        projectIndex
    );

    const selectedProject = sampleProjects[projectIndex];

    // Find each editable part of the project preview.
    const title = document.getElementById("preview-title");
    const status = document.getElementById("preview-status");
    const progressText = document.getElementById(
        "preview-progress-text"
    );
    const progressBar = document.getElementById(
        "preview-progress-bar"
    );
    const research = document.getElementById(
        "preview-research"
    );
    const script = document.getElementById("preview-script");

    // Insert the selected project's information.
    title.textContent = selectedProject.title;
    status.textContent = selectedProject.status;
    progressText.textContent = `${selectedProject.progress}%`;
    progressBar.style.width = `${selectedProject.progress}%`;
    research.textContent = selectedProject.research;
    script.textContent = selectedProject.script;
});

/*
    Type the landing-page headline one character at a time.

*/
document.addEventListener("DOMContentLoaded", () => {
    const heroTitle = document.getElementById("hero-title");

    // Check whether the user prefers reduced animation.
    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    // Stop if the heading is missing or motion is disabled.
    if (!heroTitle || reducedMotion) {
        return;
    }

    const completeText = heroTitle.dataset.text;
    let characterIndex = 0;

    // Clear the visible copy before typing begins.
    heroTitle.textContent = "";
    heroTitle.classList.add("is-typing");

    function typeNextCharacter() {
        characterIndex += 1;

        heroTitle.textContent = completeText.slice(
            0,
            characterIndex
        );

        if (characterIndex < completeText.length) {
            // Lower numbers produce faster typing.
            window.setTimeout(typeNextCharacter, 35);
        } else {
            // Remove the blinking cursor shortly after completion.
            window.setTimeout(() => {
                heroTitle.classList.remove("is-typing");
            }, 700);
        }
    }

    // Brief delay before the headline begins typing.
    window.setTimeout(typeNextCharacter, 250);
});