window.downloadFileFromStream = async (fileName, reference) => {
    const bytes = await reference.arrayBuffer();
    const url = URL.createObjectURL(new Blob([bytes]));
    const anchor = document.createElement("a");
    try {
        anchor.href = url;
        anchor.download = fileName;
        document.body.appendChild(anchor);
        anchor.click();
    } finally {
        anchor.remove();
        URL.revokeObjectURL(url);
    }
};