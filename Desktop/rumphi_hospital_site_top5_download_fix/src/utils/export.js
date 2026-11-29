
export function downloadCSV(data, filename = "rumphi-hospital-data.csv") {
  if (!data || data.length === 0) {
    alert("No data available to export.");
    return;
  }

  const headers = Object.keys(data[0]);

  const escapeCSV = (value) => {
    const text = String(value ?? "");
    return `"${text.replace(/"/g, '""')}"`;
  };

  const rows = [
    headers.map(escapeCSV).join(","),
    ...data.map((item) =>
      headers.map((header) => escapeCSV(item[header])).join(",")
    ),
  ];

  const csv = "\uFEFF" + rows.join("\n");
  const blob = new Blob([csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);

  URL.revokeObjectURL(url);
}
