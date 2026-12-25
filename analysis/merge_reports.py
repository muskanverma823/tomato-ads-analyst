from pypdf import PdfWriter

writer = PdfWriter()
writer.append("reports/Tomato_Ads_Executive_Readout.pdf")
writer.append("reports/Tomato_Ads_CFO_Memo.pdf")

with open("reports/Tomato_Ads_Final_Report.pdf", "wb") as f:
    writer.write(f)

print("Created: reports/Tomato_Ads_Final_Report.pdf")
print("Total pages:", len(writer.pages))
