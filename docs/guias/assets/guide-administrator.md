# User guide: Asset inventory for administrators

This guide is for the asset inventory administrator. You set up warehouses and categories, register and write off assets, manage providers and materials, control the IT capture devices and decide who can see costs. You can also make handovers and returns for any location.

Button, menu and field names are written exactly as they appear on screen. Buttons are shown in capital letters, for example **NEW ASSET** or **SAVE**.

## Before you start

- Sign in with your username and password. The menu is in the sidebar, under **Asset Inventory**. You also see the **Setup** submenu (**Warehouses**, **Categories**, **Capture Devices** and, for super administrators, **Inventory Codes**) and, under **People**, the **Cost Permissions** and **Providers** options.
- You work with **all locations** and all warehouses.
- **Costs:** you only see and edit them if you have the cost permission (task 19). Without it, forms show *Cost fields are restricted to users with asset cost permission.* and reports have no cost columns.
- **Dashboard:** the line under the title says *Showing all locations.* Each summary card opens the list behind its number. If the capture agent created drafts that still need an inventory number, a yellow notice shows how many there are, with the **Review drafts** link (task 17). In **Pending returns**, the **Terminated** column shows the termination date and the days since then, oldest first.
- **Lists** show up to 10 rows per page. When there are more, use **Previous**, the page numbers or **Next** below the table. The line *Showing 1–10 of N* tells you how many rows there are in total.

![Administrator dashboard](img/administrador/admin-01-dashboard.png)

### What cannot be undone

| Action | What happens | How to correct it |
|---|---|---|
| Discontinuing or retiring an asset | The asset leaves the available inventory. A discontinued asset cannot be discontinued again or moved to retired. | With **MOVE** and the **Return** type, the asset goes back to a warehouse as available. The write-off record stays in the history. |
| Revoking a capture device token | The agent using it stops working immediately. The system asks for confirmation. | **Renew token** issues a new token for the same device |
| Handovers, returns, movements and consumable operations | They cannot be deleted or edited | Record a new operation that offsets it |
| Technical sheets and asset changes | Each change creates a new version in **HISTORY** | Edit again. Earlier versions are kept. |

## Task index

**Setup**
1. [Set up warehouses](#1-set-up-warehouses)
2. [Set up categories](#2-set-up-categories)

**Assets**

3. [Register an asset](#3-register-an-asset)
4. [Edit an asset and add a photo](#4-edit-an-asset-and-add-a-photo)
5. [Fill in the technical sheet and export it to PDF](#5-fill-in-the-technical-sheet-and-export-it-to-pdf)
6. [Move an asset between warehouses](#6-move-an-asset-between-warehouses)
7. [Discontinue or retire an asset](#7-discontinue-or-retire-an-asset)
8. [Review an asset's history and audit trail](#8-review-an-assets-history-and-audit-trail)

**Handovers**

9. [Hand out, take back and reassign assets](#9-hand-out-take-back-and-reassign-assets)
10. [Take back an asset as discontinued or retired](#10-take-back-an-asset-as-discontinued-or-retired)

**Uniforms and vehicles**

11. [Register uniforms](#11-register-uniforms)
12. [Register a vehicle and update its sheet](#12-register-a-vehicle-and-update-its-sheet)

**Consumables**

13. [Manage providers](#13-manage-providers)
14. [Manage consumable materials](#14-manage-consumable-materials)
15. [Operate consumables](#15-operate-consumables)

**IT capture**

16. [Issue, renew and revoke capture tokens](#16-issue-renew-and-revoke-capture-tokens)
17. [Review pending drafts](#17-review-pending-drafts)
18. [Resolve a scan rejected because of the serial number](#18-resolve-a-scan-rejected-because-of-the-serial-number)

**Costs and reports**

19. [Grant or remove the cost permission](#19-grant-or-remove-the-cost-permission)
20. [View and edit costs](#20-view-and-edit-costs)
21. [Run and export reports](#21-run-and-export-reports)

**Computer scans**

22. [Review computers scanned by employees](#22-review-computers-scanned-by-employees)
23. [Review a scan alert or resolve a dispute](#23-review-a-scan-alert-or-resolve-a-dispute)
24. [Set a pending location](#24-set-a-pending-location)
25. [Assign the inventory number to a scanned computer](#25-assign-the-inventory-number-to-a-scanned-computer)
26. [Configure the inventory code](#26-configure-the-inventory-code)

---

## 1. Set up warehouses

**When to use it:** to create a new warehouse, correct its details or stop using it.

1. In the sidebar, open **Asset Inventory** › **Setup** and click **Warehouses**. You can also use the **WAREHOUSES** button on the dashboard.
2. To create a warehouse, click **NEW WAREHOUSE** and fill in:
   - **Code:** unique code, for example `WH-NORTH`.
   - **Name:** display name.
   - **Warehouse type:** **Central**, **Secondary** or **Discontinued** (write-off warehouse).
   - **Parent:** warehouse it depends on. Optional.
   - **Is central:** tick it only for the central warehouse. There can be only one active central warehouse.
   - **Address:** optional.
   - **Is active:** leave it ticked.
3. Click **SAVE**.
4. To edit a warehouse, use the edit button in its row. To activate or deactivate it, use the activate or deactivate button in the same row.

**Expected result:** you see **Warehouse created.** or **Warehouse status updated.**

![Warehouses](img/administrador/admin-02-warehouses.png)

![New warehouse](img/administrador/admin-03-warehouse-form.png)

**Common problems**

| Message | Solution |
|---|---|
| *Warehouse with this Code already exists.* | Use another code |
| *Move or retire active assets before deactivating this warehouse.* | The warehouse still has assets. Move them (task 6) or write off the ones that apply (task 7). |

An inactive warehouse does not receive new movements.

---

## 2. Set up categories

**When to use it:** to define the asset types and what data each one requires.

1. Open **Asset Inventory** › **Setup** › **Categories**.
2. Click **NEW CATEGORY** and fill in:
   - **Code:** unique code.
   - **Name:** display name.
   - **Kind:** **Computer**, **Tablet**, **Peripheral**, **Furniture**, **Uniform**, **Vehicle** or **Other**. It defines which sheet the asset uses: the technical sheet is for computers and tablets, the vehicle sheet for vehicles and the garment details for uniforms.
   - **Description:** optional.
   - **Requires serial:** makes the serial number mandatory.
   - **Requires inventory number:** makes the inventory number mandatory.
   - **Requires technical sheet:** indicates that the asset must have a technical sheet.
   - **Is active:** leave it ticked.
3. Click **SAVE**.

**Expected result:** you see **Asset category created.** and the category appears in the list.

![Categories](img/administrador/admin-04-categories.png)

![New category](img/administrador/admin-05-category-form.png)

A deactivated category cannot be used for new assets.

---

## 3. Register an asset

**When to use it:** when a new piece of equipment, furniture or other asset arrives. For uniforms and vehicles, use tasks 11 and 12.

1. On the dashboard, click **NEW ASSET**. You can also open **Assets** and click **NEW ASSET**.
2. Fill in:
   - **Category:**
   - **Name:**
   - **Description:**, **Brand:** and **Model:**, which are optional.
   - **Serial number:** and **Inventory number:**, if the category requires them.
   - **Current warehouse:** must be the central warehouse.
   - If you have the cost permission, also **Acquisition cost:**, **Purchase date:**, **Supplier:** and **Replacement cost:**.
3. Click **SAVE**.

**Expected result:** the asset record opens with the message **Asset created.** The asset is **Available** in **Central Warehouse**.

![Registration form](img/administrador/admin-06-new-asset-form.png)

![Asset created](img/administrador/admin-07-asset-detail.png)

**Common problems**

| Message | Solution |
|---|---|
| *Serial number is required for this category.* | Enter the serial number |
| *Inventory number is required for this category.* | Enter the inventory number |
| The serial number or inventory number already exists | Each serial number and each inventory number must be unique. Look for the existing asset before creating another one. |

---

## 4. Edit an asset and add a photo

**When to use it:** to correct details or attach a photo of the asset.

1. Open the asset record and click **EDIT**.
2. Correct the fields and click **SAVE**. You see **Asset updated.**
3. To add a photo, click **ADD PHOTO** on the asset record.
4. In **Image:**, choose the file. If needed, fill in **Caption:** and tick **Is primary:** to make it the main photo.
5. Click **UPLOAD**. You see **Asset photo added.**

![Add photo](img/administrador/admin-08-add-photo.png)

If you mark a new photo as primary, the previous one stops being primary.

**Note:** if you change the warehouse from **EDIT**, the asset cannot be handed out. For moves, use task 6.

---

## 5. Fill in the technical sheet and export it to PDF

**When to use it:** to record a computer or tablet's data by hand when the scan is not used.

1. Open the computer or tablet record and click the **TECHNICAL** tab.
2. Fill in the fields: **Hostname**, **Os name**, **Os version**, **Architecture**, **Processor**, **Cores**, **Threads**, **Ram total mb** and **Gpu**.
3. **Disks** and **Mac addresses** are written as a list in square brackets, for example:
   - **Disks**: `[{"model": "NVMe SSD", "size_gb": 512}]`
   - **Mac addresses**: `["00-11-22-33-44-66"]`
   If there is no data, leave `[]`.
4. Click **SAVE TECHNICAL SHEET**.
5. To download the sheet, click **EXPORT PDF** on the same tab.

**Expected result:** you see **Technical sheet updated.** and a new version is created in **HISTORY**.

![Technical sheet](img/administrador/admin-12-technical-sheet.png)

The **GET SYSTEM DATA / UPDATE DATA** button shows the status of your user's capture agent. To capture the data automatically, use the IT agent (task 16) or ask the device's user to use **Scan this computer** in **My Assets**.

![Capture help](img/administrador/admin-13-capture-help.png)

**Common problems**

| Message | Solution |
|---|---|
| *Enter a valid JSON.* in **Disks** or **Mac addresses** | Write the list with square brackets and quotes, as in the example in step 3 |

### View installed software

**When to use it:** to check which programs are installed on a computer or tablet.

1. Open the computer or tablet record and click the **SOFTWARE** tab, between **TECHNICAL** and **HISTORY**.
2. At the top you see the number of programs and the date and source of the last capture: **Agent** or **Self scan**.
3. To find a program, type its name, version or publisher in **Search** and click **FILTER**. **CLEAR** removes the search.

**Expected result:** the table shows **Name**, **Version**, **Publisher** and **Installed**, 10 rows per page.

![Software tab](img/administrador/admin-36-software.png)

**Rules:**
- The list is sent by the IT agent (task 16) and by the scan the user runs from **My Assets**. It cannot be edited by hand.
- Each capture replaces the whole list. If the computer could not read its programs, the previous list is kept.
- Only administrators and the employee who has the device assigned see this tab. Managers and supervisors do not see it on the devices at their location.

| Message | What it means | What to do |
|---|---|---|
| *No software has been captured yet.* | The device has not been captured since the system started storing software | Capture it with a file downloaded now: the IT agent or **Scan this computer**. Files downloaded earlier do not send the software. |
| *No programs match "…".* | The search found no programs | Check what you typed or click **CLEAR** |

---

## 6. Move an asset between warehouses

**When to use it:** to move an available asset from one warehouse to another, or to bring it back to the central warehouse.

1. Open the asset record and click **MOVE**.
2. In **To warehouse:**, choose the destination warehouse.
3. In **Movement type:**, choose:
   - **Transfer**: move between warehouses.
   - **Return**: back to a warehouse. The asset becomes available.
4. Fill in **Reason:**, which is required, and **Notes:**, which is optional.
5. Click **SAVE**.

**Expected result:** you see **Warehouse movement recorded.** and the warehouse changes in the record header.

![Move](img/administrador/admin-09-move.png)

**Common problems**
- The asset cannot be handed out: record the return first.
- The destination warehouse must be different from the current one.
- Write-off warehouses only accept discontinued or retired assets (task 7).
- Location managers can only hand out assets from the central warehouse.

---

## 7. Discontinue or retire an asset

**When to use it:** when an asset is no longer used (**Discontinued**) or is permanently written off (**Retired**).

1. Open the asset record. It must not be handed out.
2. Click **DISCONTINUE / RETIRE**.
3. In **To warehouse:**, choose a write-off warehouse.
4. Fill in **Reason:** and, if needed, **Notes:**.
5. In **Final status:**, choose **Discontinued** or **Retired**.
6. Click **SAVE**.

**Expected result:** you see **Asset status updated.** The header shows the new status and the write-off warehouse.

![Discontinue](img/administrador/admin-11-discontinue.png)

**This action cannot be undone directly.** See "What cannot be undone".

**Common problems**

| Message | Solution |
|---|---|
| *The asset is already discontinued or retired.* | The asset has already been written off |

---

## 8. Review an asset's history and audit trail

**When to use it:** to know who made which change and when, and which attempts were rejected.

1. Open the asset record.
2. On the **GENERAL** tab you will find:
   - **Assignment history**: handovers.
   - **Warehouse movements**: warehouse movements.
   - **Audit**: every action, with date and user. Rejected attempts appear as **Denied**.
3. On the **HISTORY** tab, **Version history** shows each version of the asset, with the fields that changed and their source: **Manual**, **Self scan** or the agent. The **Current** label marks the latest version.

**Assignment history**, **Warehouse movements** and **Version history** each have their own pages of 10 rows. Changing the page of one does not change the others, and paging the versions keeps the **HISTORY** tab open.

When a capture includes software, the version shows a summary: number of programs, how many were added and removed, and their names (up to 50). Only people who can see the **SOFTWARE** tab see that summary; everyone else does not see that part, in the technical sheet PDF either.

![Audit trail](img/administrador/admin-25-audit-serial-mismatch.png)

![Versions](img/administrador/admin-26-history.png)

---

## 9. Hand out, take back and reassign assets

**When to use it:** the same as the location manager, but for **any** location and warehouse.

**Hand out**
1. Open the asset record, which must be **Available**, and click **ASSIGN**.
2. Fill in **Employee:**, **Location:**, **Assigned at:** and, if needed, **Observations:**. The location must be one of the employee's locations.
3. Click **SAVE**. You see **Asset assigned.**

**Take back**
1. Open **Operations** › **Assignments** and use the yellow button in the row, or open the record and click **RETURN**.
2. Fill in **Reason:**, **Returned at:**, **Final status:** and **Destination warehouse:**.
3. Click **RETURN**. You see **Asset returned.**

**Reassign**
1. In **Assignments**, use the blue button in the row.
2. Choose the new **Employee:** and type **Reason:**.
3. Click **SAVE**. You see **Asset reassigned.**

**Pending returns**, in **Assignments**, lists the assets still held by inactive employees.

**Common problems**

| Message | Solution |
|---|---|
| *The selected location is not available for this employee.* | Choose one of the employee's locations |
| *Complete the inventory number before assigning this asset.* | The asset is an agent draft. Complete it (task 17). |
| *Only available assets can be assigned.* | The asset is not available |

---

## 10. Take back an asset as discontinued or retired

**When to use it:** when an employee returns an asset that is no longer usable.

1. Open the asset's return form, as in task 9.
2. Fill in **Reason:**.
3. In **Final status:**, choose **Discontinued** or **Retired**.
4. In **Destination warehouse:**, choose a write-off warehouse.
5. Click **RETURN**.

**Expected result:** you see **Asset returned.** The asset is discontinued or retired in the write-off warehouse.

![Return as discontinued](img/administrador/admin-10-return-discontinued.png)

**Common problems**

| Message | Solution |
|---|---|
| *Discontinued or retired assets must be moved to a discontinued warehouse.* | Choose a write-off warehouse in **Destination warehouse:** |
| *Only discontinued or retired assets can be moved to a discontinued warehouse.* | You chose a write-off warehouse with the **Available** or **Maintenance** status. Correct the status or the warehouse. |

Only administrators see the **Discontinued** and **Retired** options when taking an asset back.

---

## 11. Register uniforms

**When to use it:** when new garments arrive. Each garment is registered separately.

1. Open **Inventory** › **Uniforms** and click **NEW UNIFORM UNIT**.
2. Fill in:
   - **Category:** a uniform category.
   - **Current warehouse:**
   - **Name:**
   - **Uniform code:**, which is required and unique.
   - **Garment type:**, for example Shirt or Pants.
   - **Size:**
   - **Lot code:**
   - **Color:** and **Notes:**, which are optional.
3. Click **SAVE**.

**Expected result:** the garment record opens with the message **Uniform unit created.**

![New uniform](img/administrador/admin-14-new-uniform.png)

To replace a handed-out garment, open its record and use **REPLACE UNIFORM**. Choose the new garment and type the reason.

---

## 12. Register a vehicle and update its sheet

**When to use it:** when a vehicle arrives, or to update its mileage and documents.

**Register**
1. Open **Inventory** › **Vehicles** and click **NEW VEHICLE**.
2. Fill in the vehicle details:
   - **License plate:** and **Vin:**, which are required and unique. The plate is saved in capital letters.
   - **Year:**, **Color:**, **Vehicle type:** and **Mileage:**.
   - **Soat number:** and **Soat expiry:**.
   - **Technomechanical number:** and **Technomechanical expiry:**.
   - **Insurance number:** and **Insurance expiry:**.
3. Fill in the asset details: **Category:** (a vehicle category), **Name:** and, if the category requires it, **Inventory number:**.
4. Click **SAVE**. You see **Vehicle created.**

**Update the sheet**
1. Open the vehicle record and click **EDIT VEHICLE SHEET**.
2. Correct the details and click **SAVE**. You see **Vehicle sheet updated.**

![New vehicle](img/administrador/admin-15-new-vehicle.png)

![Vehicle sheet](img/administrador/admin-16-vehicle-sheet.png)

**Common problems**

| Message | Solution |
|---|---|
| *Inventory number is required for this category.* | Enter the inventory number |
| *Mileage cannot be lower than the current mileage.* | Mileage can never go down. Check the value. |

The expiry dates feed the **Documents** column and the **Documents due** filter of the vehicle list.

---

## 13. Manage providers

**When to use it:** to record who supplies the consumable materials.

1. Open **Asset Inventory** › **People** › **Providers**.
2. Click **NEW PROVIDER** and fill in:
   - **Code:** and **Name:**, which are required.
   - **Tax id:**, **Contact name:**, **Phone:** and **Email:**, which are optional.
   - **Vendor:** or **Subcontractor:**, to link it to the purchasing catalog. Optional.
3. Click **SAVE**. You see **Provider created.**

To edit or deactivate a provider, use the buttons in its row.

![Providers](img/administrador/admin-17-providers.png)

![New provider](img/administrador/admin-18-provider-form.png)

---

## 14. Manage consumable materials

**When to use it:** to define the materials tracked by lot, such as cable, gloves or harnesses.

1. Open **Inventory** › **Consumable Materials** and click **NEW MATERIAL**.
2. Fill in:
   - **Code:** and **Name:**
   - **Description:**, which is optional.
   - **Unit of measure:**, for example m, pair or unit.
   - **Ownership:**: **Company** if the material belongs to the company, or **Third party** if it belongs to someone else.
   - **Minimum stock:**, the minimum balance. Below this value, the lot is marked **Low**.
3. Click **SAVE**. You see **Consumable material created.**

![New material](img/administrador/admin-19-material-form.png)

---

## 15. Operate consumables

**When to use it:** to receive, consume, return and adjust material, for any job or warehouse.

The steps are the same as in the location manager guide:

| Operation | Where |
|---|---|
| Receive | **Consumables** › **RECEIVE** |
| Consume, return or adjust | Lot record › **CONSUME**, **RETURN** or **ADJUST** |
| Reconciliation | **RECONCILIATION** |
| Movements | **MOVEMENT REPORT** |

Differences for the administrator:
- **Project / work order:** is optional when receiving. A lot without a job is **not visible** to location managers or supervisors. To choose it, type at least 2 characters of the work order, the PRISM ID or the PO in the search box, and choose the order in the list below. The search shows up to 20 matches.
- In the consumables, reconciliation and movement report filters, **Project** only lists jobs that have consumables.
- With the cost permission, you can record the lot's unit cost when receiving.
- A return cannot exceed what was consumed from that lot on that job, minus what was already returned. If you choose no job and the lot has no job, the limit is what was consumed from the whole lot.

**Expected result:** when receiving you see **Consumable stock received.**

---

## 16. Issue, renew and revoke capture tokens

**When to use it:** so that an IT technician can capture the technical sheet of many computers with the `capture-agent.cmd` agent.

**Issue a token**
1. Open **Asset Inventory** › **Setup** › **Capture Devices**.
2. Under **New device token**, fill in:
   - **Employee:** the technician.
   - **Device name:** a descriptive name.
   - **Device identifier:** a unique identifier.
   - **Token expires in:** 7, 30 or 90 days, or Never. The default is 30 days.
3. Click **ISSUE TOKEN**.
4. Copy the token with **COPY** and give it to the technician through a secure channel. **It is shown only once.** Below it you see *Token copied to the clipboard.* If a red notice appears instead, the token is selected: copy it with Ctrl+C.

![Capture devices](img/administrador/admin-20-capture-devices.png)

![Token issued](img/administrador/admin-21-token-issued.png)

**Download the agent**
- Click **DOWNLOAD CAPTURE-AGENT.CMD**. The file does not contain the token, so it can be kept on a USB drive and used on several computers.
- On each computer, the technician runs the file, pastes the token and types the asset ID. If the ID is left empty, the system looks up the asset by serial number. A computer that is not registered yet is created as a draft (task 17).

**Renew a token** (expired or revoked)
1. In the device's row, choose the new expiry in the list and click the renew button (circular arrows).
2. Copy the new token, which is shown only once. You see *Capture device token renewed. Copy it now; it will not be shown again.*

![Token renewed](img/administrador/admin-24-token-renewed.png)

**Revoke a token**
1. In the device's row, click the red revoke button.
2. Confirm in the browser window. You see **Capture device token revoked.**

**The revoked token stops working immediately.** The **Expires** column shows the expiry, and the **Status** column shows **Active** or **Revoked**.

---

## 17. Review pending drafts

**When to use it:** when the capture agent finds a computer that was not registered and creates it as a draft.

1. On the dashboard, click **Review drafts** in the yellow notice. In **Capture Devices**, the notice has the link *1 draft pending review* (the number changes).
   You can also open **Assets** and choose **Review** › **Pending review**.
2. Open the draft. Next to the status you see **Pending review** and *Created without an inventory number. Complete it before assigning the asset.*
3. Click **EDIT**. Check the name, category and warehouse, and enter the **Inventory number:**.
4. Click **SAVE**.

**Expected result:** you see **Asset updated.** and the **Pending review** label disappears. From then on, the asset can be handed out.

![Pending drafts](img/administrador/admin-22-pending-review.png)

![Complete a draft](img/administrador/admin-23-complete-draft.png)

If the draft was a mistake, write off the asset (task 7). It then stops counting as pending.

---

## 18. Resolve a scan rejected because of the serial number

**When to use it:** when an employee tells you their scan was rejected because the serial number does not match.

1. Open the record of the employee's asset.
2. On the **GENERAL** tab, under **Audit**, look for the **Denied** entry. It shows the serial number reported by the computer and the registered serial number.
3. Check the serial number on the physical device's label.
4. Depending on what you find:
   - If the registered serial number is wrong, correct it with **EDIT** and ask the employee to scan again.
   - If the employee scanned another device, ask them to do it from the assigned computer.
5. If the message says the asset has no registered serial number, record it with **EDIT**.

![Audit trail with a rejection](img/administrador/admin-25-audit-serial-mismatch.png)

---

## 19. Grant or remove the cost permission

**When to use it:** to allow an administrator to view and edit the costs of assets and consumables.

1. Open **Asset Inventory** › **People** › **Cost Permissions**.
2. To find the administrator, type part of their name, username or location in **Search** and click **FILTER**. **CLEAR** removes the search.
3. The **Asset cost permission** column shows whether they have the permission (**Allowed**).
4. Click the button in the row to grant or remove the permission.

**Expected result:** you see **Asset cost permission updated.** The list keeps your search and page.

![Cost permissions](img/administrador/admin-27-cost-permissions.png)

**Important:** you can only grant or remove this permission if you are a super administrator or already have the cost permission. Nobody can change their own permission: on your own row, and on every row if you cannot grant it, the last column shows **—** instead of the button.

---

## 20. View and edit costs

**When to use it:** if you have the cost permission, to record the cost of an asset.

1. Open the asset record and click **EDIT**.
2. Fill in **Acquisition cost:**, **Purchase date:**, **Supplier:** and **Replacement cost:**. Costs cannot be negative.
3. Click **SAVE**.

**Expected result:** the record shows the **Cost** block, with **Acquisition cost** and **Replacement cost**. Reports include those columns.

![Cost fields](img/administrador/admin-28-cost-fields.png)

Costs are not shown on screens or in files exported by users without the permission.

---

## 21. Run and export reports

1. Click **Reports** in the sidebar, or **REPORTS** on the dashboard.
2. Filter by **Category**, **Status**, **Warehouse**, **Employee**, **Location** or **Search**, and click **FILTER**.
3. Click **EXPORT CSV**, **EXPORT EXCEL** or **EXPORT PDF**.

The screen shows 10 rows per page, but the count under the title (*N assets in the current report.*) and the exported files cover every row of the filter.

With the cost permission, the report adds **Acquisition cost** and **Replacement cost**. The CSV export also adds **Purchase date** and **Supplier**.

Consumables have their own exports in **Consumables** and **MOVEMENT REPORT**.

---

## 22. Review computers scanned by employees

**When to use it:** when an employee registers or transfers a computer with **SCAN A COMPUTER** from **My Assets** (see the employee guide, task 5).

The dashboard shows up to three notices, each with its link:

| Notice | Link | What to do |
|---|---|---|
| *N captured assets need review: assets created by the capture agent or by scan still need an inventory number.* | **Review drafts** | Assign the inventory number (task 25) |
| *N assets with scan alerts…* | **Review scan alerts** | Check the device state or resolve the dispute (task 23) |
| *N assets assigned by scan without a location…* | **Set locations** | Set the location (task 24) |

You can also open **Assets** and choose **Pending review**, **Scan alerts** or **Pending location** in **Review**. Only administrators see the last two filters.

![Scan alerts filter](img/administrador/admin-29-scan-alerts.png)

The system also emails you when a scan assigns a retired, discontinued or in-maintenance device, and when someone disputes a transfer.

---

## 23. Review a scan alert or resolve a dispute

**Retired or in-maintenance device assigned by scan**

1. Open the record from **Review** › **Scan alerts**. At the top you see *Scan alert: this computer was … when it was assigned by scan.*
2. Check the device. If it should stay out of use, take it back with a return (task 9 or 10).
3. Click **MARK REVIEWED**.

**Expected result:** you see *Scan alert marked as reviewed.* and the device leaves the filter.

**Transfer dispute**

1. Open the record from **Review** › **Scan alerts**. At the top you see *… disputed the transfer to …* Click **RESOLVE DISPUTE**.

![Dispute on the record](img/administrador/admin-30-dispute-banner.png)
2. Check **From**, **To**, **Transferred**, **Disputed** and **Reason**.
3. Optionally, write a note in **Note (optional)**. Both people receive it.
4. Click one of the options:
   - **CONFIRM TRANSFER**: the device stays with the person who scanned it.
   - **REVERT TRANSFER**: the device goes back to the previous person, in their previous location.
   - **CLOSE DISPUTE**: the only option when the device is no longer with the person who scanned it (for example, because it was reassigned by hand). It closes the dispute without changing the assignment.

![Resolve the dispute](img/administrador/admin-31-resolve-dispute.png)

**Expected result:** you see *Transfer confirmed. The computer stays with …*, *Transfer reverted. The computer is assigned again to …* or *Dispute closed. The computer changed hands after the transfer.* Both people get an email with the result and the dispute leaves the filter.

![Transfer reverted](img/administrador/admin-32-transfer-reverted.png)

![Close the dispute of a device that changed hands](img/administrador/admin-34-close-dispute.png)

![Dispute closed](img/administrador/admin-35-dispute-closed.png)

**Rules:**
- While the dispute is open, nobody can transfer the device to themselves by scanning it. The current holder can still scan it to update the technical sheet.
- A transfer whose device already changed hands cannot be disputed.

**Common errors**

| Message | Cause | Solution |
|---|---|---|
| *This computer changed hands after the transfer. Close the dispute instead.* | The device changed hands while you were reviewing the dispute | Open **RESOLVE DISPUTE** again and use **CLOSE DISPUTE** |
| *The previous holder is no longer active. Reassign the computer manually.* | The previous person is no longer active | Record the handover by hand (task 9) |

---

## 24. Set a pending location

**When to use it:** when the employee who scanned the device has no location in their profile. Until then, no manager or supervisor sees the device.

1. Open the record from **Review** › **Pending location**.
2. **Active assignment** shows **Pending location**. Choose the location and click **SET**.

**Expected result:** you see *Location set to …* and the device now shows in that location.

---

## 25. Assign the inventory number to a scanned computer

**When to use it:** when a device has the **Pending review** label. The record says *Assigned by scan without an inventory number. Assign one to clear the review.*

1. Open the record from **Review** › **Pending review**.
2. In **Inventory number**:
   - If codes are generated, click **GENERATE INVENTORY NUMBER**.
   - If not, type the number and click **ASSIGN**.

**Expected result:** you see *Inventory number … assigned.* and **Pending review** disappears. The change is recorded in **HISTORY**.

**Rules:**
- The number must be unique. A generated code skips numbers another asset already uses.
- A device that already has a number does not show this option; to change it, use **EDIT** (task 4).
- Location managers can also do this, but only for devices assigned in their location.

---

## 26. Configure the inventory code

**Who can do it:** only a super administrator. Other administrators do not see the option.

1. In **Setup**, click **Inventory Codes**.
2. Fill in the fields:
   - **Generate inventory numbers automatically**: check it so the system generates the code; unchecked, the code is typed by hand.
   - **Prefix**: optional, for example `WC-`.
   - **Number length**: digits of the consecutive number, from 1 to 12, padded with zeros.
   - **Next number**: number for the next code.
3. Click **SAVE**.

**Expected result:** you see *Inventory code settings saved.* Under **Current settings**, **Next code** shows the next code, for example `WC-00001`, and **Pending review** how many devices are waiting for a number.

![Inventory code settings](img/administrador/admin-33-inventory-code-settings.png)

---

## Glossary

| Term | Meaning |
|---|---|
| Central warehouse | The only warehouse from which location managers can hand out assets |
| Write-off warehouse (**Discontinued**) | Warehouse that only receives discontinued or retired assets |
| **Discontinued** / **Retired** | Out of use / permanently written off |
| Draft (**Pending review**) | Asset created by the capture agent or by an employee's scan, waiting for its inventory number |
| Transfer by scan | A computer moving to the person who scans it, after they confirm. The previous holder can dispute it for 7 days. |
| Pending location (**Pending location**) | Assignment made by scan to an employee without a location |
| Capture token | Key the IT agent uses to send technical sheets. It is shown only once. |
| Audit trail | Record of every action and every rejected attempt, with date and user |
| Version | Copy of the asset data after each change |
| Cost permission | Authorization to view and edit costs |

## Frequently asked questions

**Why can't a location manager hand out an asset that I see as available?**
Because it is not in the central warehouse. Move it with **MOVE** (task 6).

**Why can't a manager or supervisor see a consumables lot?**
Because the lot has no job, or the job belongs to another location.

**Can I recover an asset discontinued by mistake?**
Yes. Use **MOVE** with the **Return** type to a regular warehouse. The write-off record stays in the history.

**The technician lost the token. What should I do?**
Revoke the token and renew it (task 16). The old token stops working.

**What does a read-only user see?**
They can look up the inventory, but cannot record anything. They can view and export **Reports**, always without costs. Their menu does not show **Setup**, **Consumable Materials**, **Cost Permissions** or **Providers**.
