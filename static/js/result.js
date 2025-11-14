const skillsFilter = document.querySelector(".skills-filter");
const submitButton = document.querySelector(".submit");
const excelButton = document.querySelector("#btn");
const pdfButton = document.querySelector("#btn1");
const rows = document.querySelectorAll("#result-card tr:not(#headings)");

submitButton.addEventListener("click", function (e) {
    e.preventDefault();

    const filterText = skillsFilter.value.trim().toLowerCase();

    if (filterText === "") {
        alert("PLEASE FILL THE SKILLS FILTER");
        return;
    }

    let matchFound = false;

    rows.forEach((row) => {
        const skillsCell = row.cells[3]; // 4th column (Skills)
        const skills = skillsCell.textContent.toLowerCase();

        if (skills.includes(filterText)) {
            row.style.display = "";
            matchFound = true;
        } else {
            row.style.display = "none";
        }
    });

    if (!matchFound) {
        alert("No matching skills found in results.");
    }
});

excelButton.addEventListener("click", () => {
    fetch("/export_excel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "excel" }),
    })
        .then((response) => response.blob())
        .then((blob) => {
            const link = document.createElement("a");
            link.href = window.URL.createObjectURL(blob);
            link.download = "results.xlsx";
            link.click();
        });
});

pdfButton.addEventListener("click", () => {
    fetch("/export_pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "pdf" }),
    })
        .then((response) => response.blob())
        .then((blob) => {
            const link = document.createElement("a");
            link.href = window.URL.createObjectURL(blob);
            link.download = "results.pdf";
            link.click();
        });
});
