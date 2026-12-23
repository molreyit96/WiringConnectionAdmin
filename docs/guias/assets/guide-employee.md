# User guide: My assets (employees)

This guide is for every employee who has company equipment, uniforms or vehicles in their care. It explains how to see what is assigned to you, how to update your computer's technical sheet and how to register a computer that is not in your list.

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
| Confirming the transfer of someone else's computer | Not from your screen. The other person can dispute it for 7 days and an administrator decides. |

## Task index

1. [View my assets](#1-view-my-assets)
2. [View the details of an assigned asset](#2-view-the-details-of-an-assigned-asset)
3. [Scan my computer](#3-scan-my-computer)
4. [Cancel a pending scan](#4-cancel-a-pending-scan)
5. [Scan a computer that is not in my list](#5-scan-a-computer-that-is-not-in-my-list)
6. [Dispute a transfer](#6-dispute-a-transfer)
7. [What to do if some information is wrong or an asset is missing](#7-what-to-do-if-some-information-is-wrong-or-an-asset-is-missing)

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

![Software tab](img/empleado/empleado-13-software.png)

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

## 5. Scan a computer that is not in my list

**When to use it:** when you use a company computer that does not appear in **My Assets**: a new one nobody registered, one that was in a warehouse, or one that someone else had and you now use.

**Requirements:**
- Be using the computer you are going to scan, with Windows 10 or 11.
- The computer must belong to the company. Do not scan personal devices or virtual machines.

1. **On the computer you are going to scan**, open **My Assets**.
2. In the **Computer not in your list?** card, click **SCAN A COMPUTER**.
3. In the window, check *By scanning, you confirm that this computer is company property.* and click **DOWNLOAD SCAN FILE**.
   The button does not download anything until you check the box.

![Scan a computer](img/empleado/empleado-08-scan-a-computer.png)
4. `register-scan.cmd` downloads and the button changes to **WAITING FOR SCAN…**. Open the file.
   If Windows shows "Windows protected your PC", click **More info** and then **Run anyway**.
5. The black window repeats the warning, shows the serial number, brand and model, and sends the data. Close it with any key.
6. Go back to **My Assets** and wait for the result.

**Expected result:** a window shows the result. When you close it, the page reloads and the computer appears in your list.

| Window title | What happened |
|---|---|
| **Computer registered** | The computer did not exist in the system. It was registered and assigned to you. An administrator will add its inventory number. |
| **Computer assigned to you** | The computer was registered and free. It is now assigned to you. |
| **Technical sheet updated** | The computer was already yours. Only its technical sheet was updated. |
| **Computer transferred to you** | The computer belonged to someone else and you confirmed the transfer (see below). |

**If the computer belongs to someone else:** before anything changes, the card shows *This computer is assigned to … Confirm to transfer it to you.* and the time left.
- **CONFIRM TRANSFER** moves it to you right away. The other person gets an email and can dispute it for 7 days.
- **DECLINE** leaves it as it was.
- If you do nothing for 30 minutes, the transfer expires and nothing changes: *The transfer confirmation expired. Scan the computer again.*

![Confirm the transfer](img/empleado/empleado-09-confirm-transfer.png)

**Rules:**
- The file works **only once** and expires after **30 minutes**. While you wait, **CANCEL SCAN** voids it.
- You can have up to **3** computers or tablets assigned in total.
- If your profile has no location, the device is assigned with a pending location until an administrator sets it.
- If the device was retired, discontinued or in maintenance, it is assigned to you anyway and the administrators are notified.

**Common errors**

| Message | What it means | What to do |
|---|---|---|
| *This scan comes from a virtual machine…* | You ran the file on a virtual machine | Run it on the physical computer |
| *This computer reports a generic serial number…* | The manufacturer did not record a real serial number | Ask an administrator to register the computer |
| *You already have 3 computers or tablets assigned…* | You reached the limit | Return one or talk to an administrator |
| *The serial number … belongs to an asset that is not a computer or tablet…* | The serial number belongs to another type of asset | Tell an administrator |
| *A computer scan is already waiting…* | You already have a pending file | Run that file, or click **CANCEL SCAN** and request another one |
| **Scan expired** | More than 30 minutes passed | Click **SCAN A COMPUTER** again |
| *This computer has an open transfer dispute…* | Someone disputed the last transfer of that computer | Wait until an administrator resolves the dispute, then scan it again |

---

## 6. Dispute a transfer

**When to use it:** when someone else scanned a computer that was assigned to you, it was transferred to them, and you do not agree.

1. Open **My Assets**. Under **Transferred from you** you see *… was transferred to … on …* and the deadline to dispute it.

![Transfers from you](img/empleado/empleado-10-transferred-from-you.png)
2. Click **DISPUTE TRANSFER**.
3. Write the reason in **Reason** (up to 500 characters) and click **DISPUTE TRANSFER**.

![Dispute the transfer](img/empleado/empleado-11-dispute-transfer.png)

**Expected result:** you see *Transfer disputed. An administrator will review it.* and the row says *Disputed on …, waiting for an administrator.* Meanwhile, the device stays with the other person. When an administrator decides, you get an email and the row says *An administrator confirmed the transfer.* or *An administrator returned it to you.*

![Transfer disputed](img/empleado/empleado-12-transfer-disputed.png)

**Rules:**
- You can dispute only within **7 days** of the transfer, and only once. After that, the button no longer appears.
- If the computer changed hands after the transfer (for example, you got it back by scanning it), the transfer no longer appears under **Transferred from you** and can no longer be disputed.
- While the dispute is open, nobody can transfer that computer to themselves by scanning it, not even you.
- If an administrator closes the dispute because the device changed hands, the row says *An administrator closed the dispute because the computer changed hands.*

![Dispute closed](img/empleado/empleado-14-dispute-closed.png)
- You also get an email when the transfer is confirmed.

---

## 7. What to do if some information is wrong or an asset is missing

| Situation | What to do |
|---|---|
| I have a computer that does not appear in **My Assets** | Scan it with **SCAN A COMPUTER** (task 5) |
| I have other equipment that does not appear in **My Assets** | Tell your location manager so they can record the handover |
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
| Transfer | A computer moving from one person to another when it is scanned and confirmed |
| Dispute | A claim by the previous holder, reviewed by an administrator |

## Frequently asked questions

**Does the scan install anything on my computer?**
No. The file only reads the device's technical data, sends it once and closes.

**Who can see the programs installed on my computer?**
You, while the device is assigned to you, and the administrators. Your manager and your supervisor cannot see them.

**Can I scan a coworker's computer?**
With **SCAN THIS COMPUTER**, no: it only updates devices assigned to you. With **SCAN A COMPUTER** you can scan it if you now use it, but the system asks you to confirm the transfer, emails your coworker, and they can dispute it for 7 days.

**Why does the browser or Windows warn me about the file?**
Because it is a file that runs and is not commonly downloaded. If you downloaded it yourself from **My Assets**, you can continue as described in task 3.

**I have a read-only user. What can I do?**
You can open the dashboard, the lists and the inventory records to look things up, but you cannot record or change anything. The menu only shows the screens you can open. In **Reports** you can view and export the asset report, always without costs; **Setup** does not appear. **My Assets** and the scan work the same as for any employee.

**When I open a screen I see "Access denied". What should I do?**
That screen is not available for your profile. Use **GO BACK** to return to the previous screen, or **ASSET INVENTORY DASHBOARD** or **HOME** to start over. The side menu is still available.
