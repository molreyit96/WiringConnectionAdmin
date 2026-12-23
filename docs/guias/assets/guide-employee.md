# User guide: My assets (employees)

This guide is for every employee who has company equipment, uniforms or vehicles in their care. It explains how to see what is assigned to you and how to update your computer's technical sheet.

Button, menu and field names are written exactly as they appear on screen. Buttons are shown in capital letters, for example **SCAN THIS COMPUTER**.

## Before you start

- Sign in with your username and password. The menu is in the left sidebar, under **Asset Inventory**.
- You only see the assets assigned to you. You do not see costs, providers or other people's assets.
- You cannot record handovers or returns. Your location manager or an administrator does that.
- Lists show up to 10 rows per page. When there are more, use **Previous**, the page numbers or **Next** below the table. The line *Showing 1–10 of N* tells you how many rows there are in total.

### What can be undone

| Action | Can it be undone? |
|---|---|
| Requesting the scan file | Yes: with **CANCEL SCAN**, as long as you have not run it |
| Running the scan | No. The technical data is recorded and a version is saved in the device history. |

## Task index

1. [View my assets](#1-view-my-assets)
2. [View the details of an assigned asset](#2-view-the-details-of-an-assigned-asset)
3. [Scan my computer](#3-scan-my-computer)
4. [Cancel a pending scan](#4-cancel-a-pending-scan)
5. [What to do if some information is wrong or an asset is missing](#5-what-to-do-if-some-information-is-wrong-or-an-asset-is-missing)

---

## 1. View my assets

**When to use it:** to check which equipment, uniforms or vehicles are in your care, and which ones you have returned.

1. In the sidebar, open **Asset Inventory** › **People** and click **My Assets**.
2. Check the table:
   - **Asset**: name of the asset.
   - **Category**: type of asset.
   - **Delivered**: handover date.
   - **Location**: location of the handover.
   - **Returned**: return date, or "—" if you still have it.
   - **Status**: **Assigned** if you have it now; **Closed** if you have returned it.
   - **Technical sheet**: technical sheet scan, for computers and tablets only.

**Expected result:** you see your current and past assets. If you have none, you see *You have no assigned assets.* If you have more than 10 records, the rest are on the next pages.

![My assets](img/empleado/empleado-01-my-assets.png)

---

## 2. View the details of an assigned asset

**When to use it:** to see the serial number, category or technical sheet of an asset assigned to you.

1. In the sidebar, open **Asset Inventory** › **Inventory** and click **Assets**. **Uniforms** and **Vehicles** are there too.
2. Click the asset name.

**Expected result:** only the assets currently assigned to you appear. The record shows:
- the **GENERAL** tab, with the asset details;
- the **TECHNICAL** tab, with the technical data (computers and tablets only);
- the **SOFTWARE** tab, with the installed programs (computers and tablets only). You can search by name, version or publisher. You stop seeing it when you return the device;
- the **HISTORY** tab, with the change history.

![My assets in the list](img/empleado/empleado-07-asset-list.png)

---

## 3. Scan my computer

**When to use it:** when IT or an administrator asks you to update the technical sheet of your computer or tablet: operating system, processor, memory, disks, network and installed programs.

**Requirements:**
- You must be using the computer you are going to scan.
- The computer must run Windows 10 or 11.
- The computer must be assigned to you.

1. **On the computer you are going to scan**, open **My Assets**.
2. In that computer's row, click **SCAN THIS COMPUTER**. If you do not see the row, look for it on the next pages of the list.
3. A file with a name like `scan-27.cmd` downloads, and the button changes to **WAITING FOR SCAN…**.
   If the browser warns that the file is not commonly downloaded, choose **Keep**.
4. Open the downloaded file.
   If Windows shows "Windows protected your PC", click **More info** and then **Run anyway**.
5. A black window opens showing the serial number, the computer name and the result. Close it with any key.
6. Go back to **My Assets** and wait. The page checks the result by itself every few seconds. If you reload it or come back later, it keeps waiting as long as the file is still valid.

![Waiting for the scan](img/empleado/empleado-02-waiting-scan.png)

**Expected result:** the **Scan completed** window appears with the number of fields updated, for example *10 fields updated in the technical sheet.* After 10 seconds the device record opens on the **TECHNICAL** tab.
- **View details** opens the record right away.
- **Stay here** cancels the page change.

![Scan completed](img/empleado/empleado-05-scan-completed.png)

![Updated technical sheet](img/empleado/empleado-06-technical-sheet.png)

**Rules:**
- The file works **only once** and expires after **30 minutes**.
- There can only be one pending scan per device.
- You can request up to 10 scans per hour.
- The scan only updates the technical sheet and the list of installed programs. It does not change the inventory number, the registered serial number or the assignment, and it does not delete data the computer does not report.

**Common problems**

If the scan is rejected, the **Scan rejected** window appears with the reason. Close it with **CLOSE**. The reason is also written in red below the button.

![Scan rejected](img/empleado/empleado-03-scan-rejected.png)

| Message | What it means | What to do |
|---|---|---|
| **Scan rejected** with *The serial number of this computer does not match this asset.* and the values *This computer* and *Registered* | You ran the file on another computer, or the registered serial number is wrong | Run the file on the assigned computer. If that is the right one, send both serial numbers to an administrator. |
| *This computer reports a generic serial number…* | The manufacturer did not record a real serial number | Tell an administrator |
| *This asset has no registered serial number…* | The asset has no serial number on record | Ask an administrator to record the serial number |
| *A scan is already waiting for this computer…* | There is already a pending file | Run that file, or click **CANCEL SCAN** and request another one |
| *This file was already used. Request a new scan from My Assets.* (in the black window) | You ran the same file twice | Click **SCAN THIS COMPUTER** and use the new file |
| *This scan was cancelled in My Assets…* (in the black window) | You ran a file you had cancelled | Use the most recent file |
| **Scan file expired** or *The scan link has expired…* | More than 30 minutes passed | Click **SCAN THIS COMPUTER** again |
| *You can request up to 10 scans per hour…* | You reached the limit | Wait and try again later |
| *This computer is no longer assigned to you…* | The assignment was closed before the scan | Ask an administrator |
| **SCAN THIS COMPUTER** does not appear | The asset is not a computer or tablet, or it is not assigned to you | Ask your location manager |

---

## 4. Cancel a pending scan

**When to use it:** if you downloaded the file on the wrong computer, lost it or want to start over.

1. Open **My Assets**.
2. In the computer's row, click **CANCEL SCAN**.

**Expected result:** you see *Scan cancelled. You can request a new scan.* and **SCAN THIS COMPUTER** is available again. The cancelled file no longer works: if you run it, the black window tells you so.

![Cancel scan](img/empleado/empleado-04-cancel-scan.png)

---

## 5. What to do if some information is wrong or an asset is missing

| Situation | What to do |
|---|---|
| I have a piece of equipment that does not appear in **My Assets** | Tell your location manager so they can record the handover |
| An asset I already returned still appears | Tell your location manager so they can record the return |
| The serial number or the device name is wrong | Tell an inventory administrator |

---

## Glossary

| Term | Meaning |
|---|---|
| Asset | Company equipment, furniture, uniform or vehicle with its own record |
| Assignment | Record that an asset is in your care from a given date |
| Technical sheet | Computer data: operating system, processor, memory, disks and network |
| Scan | Automatic reading of the technical sheet with the file you download from **My Assets** |
| Serial number | Number the manufacturer records on the device |

## Frequently asked questions

**Does the scan install anything on my computer?**
No. The file only reads the device's technical data, sends it once and closes.

**Who can see the programs installed on my computer?**
You, while the device is assigned to you, and the administrators. Your manager and your supervisor cannot see them.

**Can I scan a coworker's computer?**
No. You can only scan the devices assigned to you, and only from that same device.

**Why does the browser or Windows warn me about the file?**
Because it is a file that runs and is not commonly downloaded. If you downloaded it yourself from **My Assets**, you can continue as described in task 3.

**I have a read-only user. What can I do?**
You can open the dashboard, the lists and the inventory records to look things up, but you cannot record or change anything. The menu only shows the screens you can open. In **Reports** you can view and export the asset report, always without costs; **Setup** does not appear. **My Assets** and the scan work the same as for any employee.

**When I open a screen I see "Access denied". What should I do?**
That screen is not available for your profile. Use **GO BACK** to return to the previous screen, or **ASSET INVENTORY DASHBOARD** or **HOME** to start over. The side menu is still available.
