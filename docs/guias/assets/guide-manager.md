# User guide: Asset inventory for location managers

This guide is for the manager of a location. It explains how to hand out, take back and transfer equipment, uniforms and vehicles for the staff at your location, and how to record the consumable materials used on your jobs.

Button, menu and field names are written exactly as they appear on screen. Buttons are shown in capital letters, for example **ASSIGN** or **SAVE**.

## Before you start

- Sign in with your username and password. The inventory menu is in the left sidebar, under **Asset Inventory**.
- You work only with **your location**, the one shown next to your name at the top of the screen. You cannot choose another one.
- In the inventory you see:
  - the assets handed out to staff at your location;
  - the assets **available in the central warehouse** (**Central Warehouse**). These are the only ones you can hand out.
- You do not see costs, providers or the inventory setup, and you cannot register new assets. For that, contact an inventory administrator.
- Lists show up to 10 rows per page. When there are more, use **Previous**, the page numbers or **Next** below the table. The line *Showing 1–10 of N* tells you how many rows there are in total.

### What can be undone

Every handover, return, reassignment, uniform replacement and consumable movement is recorded in the history and **cannot be deleted or edited**. If you make a mistake, correct it with a new operation:

| Mistake | How to correct it |
|---|---|
| You handed an asset to the wrong person | Use **Reassign an asset** to move it to the right person |
| You recorded a return by mistake | Hand the asset out again with **Hand out an asset** |
| You recorded the wrong quantity of a consumable | Use **Adjust a lot balance** |

The original record remains visible in the history.

## Task index

1. [View the inventory dashboard](#1-view-the-inventory-dashboard)
2. [Find an asset](#2-find-an-asset)
3. [Hand out an asset to an employee](#3-hand-out-an-asset-to-an-employee)
4. [Record an asset return](#4-record-an-asset-return)
5. [Reassign an asset to another employee](#5-reassign-an-asset-to-another-employee)
6. [Review pending returns from staff who left](#6-review-pending-returns-from-staff-who-left)
7. [Replace a uniform](#7-replace-a-uniform)
8. [Hand out a vehicle](#8-hand-out-a-vehicle)
9. [Record a vehicle return](#9-record-a-vehicle-return)
10. [Check vehicle documents that are about to expire](#10-check-vehicle-documents-that-are-about-to-expire)
11. [Receive consumable materials](#11-receive-consumable-materials)
12. [Record material consumption](#12-record-material-consumption)
13. [Record returned leftover material](#13-record-returned-leftover-material)
14. [Adjust a lot balance](#14-adjust-a-lot-balance)
15. [Review the consumables reconciliation](#15-review-the-consumables-reconciliation)
16. [Run and export reports](#16-run-and-export-reports)
17. [View my own assets](#17-view-my-own-assets)
18. [Assign the inventory number to a scanned computer](#18-assign-the-inventory-number-to-a-scanned-computer)

---

## 1. View the inventory dashboard

**When to use it:** to see at a glance how many assets there are, how many are handed out and which returns are pending at your location.

1. In the sidebar, open **Asset Inventory** and click **Dashboard**.
2. The line under the title tells you which data you see, for example *Showing UAT North and available stock in central warehouses.*
3. Check the summary cards: **Assets**, **Available**, **Assigned**, **Discontinued / retired**, **Active assignments** and **Pending returns**. Click a card to open the list behind that number. For example, **Available** opens the asset list filtered by **Available**.
4. To see all handovers, click **VIEW ALL** in the **Recent active assignments** box.
5. In the **Pending returns** box, the **Terminated** column shows the employee's termination date and, below it, how many days have passed since then. The oldest cases come first. Click **VIEW ALL** to see the full list.

**Expected result:** you see the figures and lists for your location and for the central warehouse.

![Inventory dashboard](img/manager/manager-01-dashboard.png)

---

## 2. Find an asset

**When to use it:** to find a piece of equipment and see its status, who has it and its history.

1. In the sidebar, open **Asset Inventory** › **Inventory** and click **Assets**.
2. If needed, choose a filter: **Category**, **Status**, **Warehouse** or **Review**. In **Status**, the **Discontinued / retired** option shows both kinds of written-off assets.
3. In **Search**, type the name, the inventory number or the serial number.
4. Click **FILTER**.
5. Click the asset name to open its record.

**Expected result:** the record has three tabs:
- **GENERAL**: asset details, handovers and movements.
- **TECHNICAL**: technical data, for computers and tablets only.
- **HISTORY**: versions and changes.

Computers and tablets assigned to you also show the **SOFTWARE** tab, with the installed programs. It does not appear on the other devices at your location.

![Asset list](img/manager/manager-02-asset-list.png)

![Record of an available asset](img/manager/manager-03-asset-detail.png)

**Common problems**

| Problem | Solution |
|---|---|
| I cannot find an asset I know exists | You only see assets handed out at your location and assets available in the central warehouse. If it is in another warehouse or under maintenance, ask an administrator to move it to the central warehouse. |

---

## 3. Hand out an asset to an employee

**When to use it:** when an employee at your location receives an available piece of equipment, furniture or uniform.

1. Find the asset and open its record (see task 2). It must be **Available** and in **Central Warehouse**.
2. Click **ASSIGN**.
3. In **Employee:**, choose the employee. The list only shows staff from your location.
4. **Location:** shows your location. You do not need to change it.
5. In **Assigned at:**, check the handover date and time. It defaults to now.
6. If needed, add a note in **Observations:**, for example the condition of the equipment or the accessories you hand over.
7. Click **SAVE**.

**Expected result:** you return to the asset record with the message **Asset assigned.** The status changes to **Assigned**, and the handover appears in **Assignment history** and in **Assignments**.

![Handover form](img/manager/manager-04-assign-form.png)

![Handover recorded](img/manager/manager-06-assign-ok.png)

**Common problems**

| Message or problem | What it means | Solution |
|---|---|---|
| The employee does not appear in **Employee:** | The list only shows staff from your location | If the employee works at your location but does not appear, ask an administrator to check the employee's location. |
| *Managers can only assign available assets from the central warehouse.* | The asset is not in the central warehouse | Ask an administrator to move the asset to the central warehouse |
| *Only available assets can be assigned.* | The asset is already handed out or not available | Check the status on the record. If someone else has it, use **Reassign an asset**. |
| *Complete the inventory number before assigning this asset.* | The asset does not have an inventory number yet | Ask an administrator to record the inventory number |
| I do not see the **ASSIGN** button | The asset is not **Available** | Check the asset status |

---

## 4. Record an asset return

**When to use it:** when an employee gives back a piece of equipment, furniture or uniform.

1. In the sidebar, open **Asset Inventory** › **Operations** and click **Assignments**.
2. On the **ACTIVE** tab, find the asset's row.
3. Click the yellow button with the circular arrow (return), at the right end of the row.
   You can also open the asset record and click **RETURN**.
4. In **Reason:**, type the reason for the return. It is required.
5. In **Returned at:**, check the return date and time.
6. In **Final status:**, choose the status the asset is left in:
   - **Available**: ready to be handed out again.
   - **Maintenance**: needs repair.
7. In **Destination warehouse:**, leave **Central Warehouse**.
8. Click **RETURN**.

**Expected result:** you return to the handover list with the message **Asset returned.** The handover moves to **HISTORY** as **Closed**.

![Handover list](img/manager/manager-07-assignments.png)

![Return form](img/manager/manager-09-return-form.png)

**Important:** if you choose **Maintenance**, or a warehouse other than **Central Warehouse**, the asset no longer appears in your lists and you cannot hand it out again. An administrator will have to bring it back to the central warehouse.

**Common problems**

| Message or problem | What it means | Solution |
|---|---|---|
| *Only discontinued or retired assets can be moved to a discontinued warehouse.* | You chose a warehouse for discontinued assets | Choose **Central Warehouse**. If the asset is damaged beyond repair, return it as **Maintenance** and tell an administrator so they can write it off. |
| *This field is required.* below **Reason:** | The reason is missing | Type the reason |
| The return date is earlier than the handover | A return cannot be earlier than the handover | Correct **Returned at:** |

---

## 5. Reassign an asset to another employee

**When to use it:** when an asset passes directly from one employee to another without going back to the warehouse.

1. Open **Asset Inventory** › **Operations** › **Assignments**.
2. On the **ACTIVE** tab, find the asset's row.
3. Click the blue button with two people (reassign), at the right end of the row.
4. Under the **Reassign Asset** title you see who has the asset now, after the word *currently*.
5. In **Employee:**, choose the new person responsible.
6. Check **Location:** and **Assigned at:**.
7. In **Reason:**, type the reason for the change. It is required.
8. If needed, fill in **Observations:**.
9. Click **SAVE**.

**Expected result:** you return to the handover list with the message **Asset reassigned.** The previous handover is closed in **HISTORY**, and the new one appears in **ACTIVE**.

![Reassign form](img/manager/manager-08-reassign-form.png)

**Common problems**

| Message | Solution |
|---|---|
| The new person does not appear in **Employee:** | The list only shows staff from your location. If they work there, ask an administrator to check their location. |
| *Managers can only reassign assets within their exact location.* | The asset is handed out at another location. Ask an administrator to reassign it. |
| *This field is required.* below **Reason:** | Type the reason |

---

## 6. Review pending returns from staff who left

**When to use it:** to recover assets still held by employees who are no longer active.

1. Open **Asset Inventory** › **Operations** › **Assignments**.
2. Click the **PENDING RETURNS** tab.
3. Check the **Termination date** column, which shows the employee's leaving date. If it says **No valid date**, the recorded date cannot be read. Ask Human Resources to correct it.
4. When you recover the asset, record the return with the yellow button, as in task 4.

**Expected result:** the asset leaves the pending list.

![Pending returns](img/manager/manager-26-pending-returns.png)

---

## 7. Replace a uniform

**When to use it:** when an employee exchanges a garment for another, for example for a different size or because of wear.

1. Find the handed-out garment in **Asset Inventory** › **Inventory** › **Assets** or in **Uniforms**, and open its record.
2. Click **REPLACE UNIFORM**.
3. In **New uniform:**, choose the new garment. Only available garments are listed.
4. In **Reason:**, type the reason. It is required.
5. If needed, fill in **Observations:**.
6. Click **REPLACE**.

**Expected result:** the record of the new garment opens with the message **Uniform replaced.** The new garment is handed to the same employee. The **Replaces** field shows the code of the previous garment, which becomes available again.

![Uniform list](img/manager/manager-10-uniforms.png)

![Uniform replacement](img/manager/manager-11-replace-uniform.png)

**Common problems**

| Message or problem | Solution |
|---|---|
| The garment I need is not listed in **New uniform:** | Only available garments are listed. Ask an administrator to register the garment. |
| *Managers can only assign available assets from the central warehouse.* | The new garment is not in the central warehouse. Ask an administrator to move it. |

---

## 8. Hand out a vehicle

**When to use it:** when an employee at your location receives a vehicle.

1. In the sidebar, open **Asset Inventory** › **Inventory** and click **Vehicles**.
2. Click the vehicle name. It must be **Available**.
3. Click **ASSIGN**.
4. Fill in **Employee:**, **Assigned at:** and, if needed, **Observations:**.
5. In **Initial mileage:**, enter the odometer reading. It defaults to the last recorded mileage.
6. Click **SAVE**.

**Expected result:** you return to the vehicle record with the message **Vehicle assigned.**

![Vehicle list](img/manager/manager-12-vehicles.png)

![Vehicle handover](img/manager/manager-13-assign-vehicle.png)

**Common problems**

| Message | Solution |
|---|---|
| *Initial mileage cannot be lower than the current mileage.* | Mileage can never go down. Check the odometer and enter a value equal to or higher than the recorded one. If the recorded value is wrong, tell an administrator. |
| The employee does not appear in **Employee:** | The list only shows staff from your location. If they work there, ask an administrator to check their location. |

---

## 9. Record a vehicle return

**When to use it:** when an employee returns a vehicle.

1. Open the vehicle record and click **RETURN**.
   You can also do it from **Assignments**, with the yellow button.
2. Fill in **Reason:**, which is required, and **Returned at:**.
3. In **Final status:**, choose **Available** or **Maintenance**.
4. In **Destination warehouse:**, leave **Central Warehouse**.
5. In **Final mileage:**, enter the odometer reading.
6. Click **RETURN**.

**Expected result:** you return to the handover list with the message **Vehicle returned.** The vehicle mileage is updated.

![Vehicle return](img/manager/manager-14-return-vehicle.png)

**Common problems:** the final mileage cannot be lower than the initial mileage. The warnings about **Maintenance** and warehouses in task 4 also apply here.

---

## 10. Check vehicle documents that are about to expire

**When to use it:** to anticipate the expiry of the SOAT, the technomechanical inspection or the insurance.

1. Open **Asset Inventory** › **Inventory** › **Vehicles**.
2. In **Documents due**, choose **Next 30 days**, **Next 60 days** or **Next 90 days**.
3. Click **FILTER**.

**Expected result:** the **Documents** column shows each document with the days left, for example *SOAT 15d*.

---

## 11. Receive consumable materials

**When to use it:** when installation materials arrive at the warehouse for a job at your location, such as gloves, harnesses or cable.

1. In the sidebar, open **Asset Inventory** › **Inventory** and click **Consumables**.
2. Click **RECEIVE**.
3. Fill in the fields:
   - **Material:** the material received.
   - **Provider:** the provider.
   - **Warehouse:** where it is stored.
   - **Project / work order:** the job or project. It is required for you. Type at least 2 characters of the work order, the PRISM ID or the PO in the search box. Below it you see how many orders were found, for example *1 work order found. Choose one below.* Then choose the order in the list underneath. The search shows up to 20 orders; if you see *(first 20, refine the search)*, type more characters.
   - **Lot code:** the lot code. If a lot with the same material, code, warehouse and provider already exists, the quantity is added to that lot.
   - **Quantity:** the quantity received.
   - **Received date:** the date of receipt.
   - **Notes:** optional.
4. Click **SAVE**.

**Expected result:** the lot record opens with the message **Consumable stock received.** **Received** and **On hand** increase by the quantity received.

![Consumables list](img/manager/manager-15-consumables.png)

![Receipt form](img/manager/manager-17-receive-form.png)

**Common problems**

| Message or problem | Solution |
|---|---|
| *This field is required.* | A required field is missing. The message appears in red below the missing field. |
| The lot already belongs to another job | A lot belongs to a single job. Use another lot code. |
| The job is not listed, or you see *No work orders match "…"* | Only jobs from your location are listed. Check the number you typed, or search by PRISM ID or PO. |
| *Type at least 2 characters.* | The search starts with 2 characters. Keep typing. |

![Required-field warning](img/manager/manager-16-receive-error.png)

---

## 12. Record material consumption

**When to use it:** when a crew uses material from a lot on the job.

1. Open **Consumables** and click the material name. You can also use the minus-sign button at the right end of the row.
2. On the lot record, click **CONSUME**.
3. **Project / work order:** comes filled with the lot's job.
4. In **Responsible employee:**, choose the person who receives the material. The list only shows staff from your location.
5. Fill in **Quantity:**, the date and, if needed, **Notes:**.
6. Click **SAVE**.

**Expected result:** you return to the lot record with the message **Consumable stock consumed.** **On hand** decreases by the quantity consumed.

![Lot record](img/manager/manager-18-lot-detail.png)

![Consumption record](img/manager/manager-19-consume-form.png)

**Common problems**

| Message | Solution |
|---|---|
| *Consumption cannot exceed the available stock.* | The quantity is greater than **On hand**. Check the quantity or record the missing receipt first. |

---

## 13. Record returned leftover material

**When to use it:** when the crew brings back unused material to the warehouse.

1. Open the lot record and click **RETURN**.
2. Check **Project / work order:** and choose in **Employee returning:** the person returning the material. The list only shows staff from your location.
3. Fill in **Quantity:**, the date and, if needed, **Notes:**.
4. Click **SAVE**.

**Expected result:** you return to the lot record with the message **Consumable stock returned.** **On hand** increases.

![Consumable return](img/manager/manager-20-return-consumable.png)

**Common errors**

| Message | What it means | Solution |
|---|---|---|
| *You can return at most … consumed from this lot for this project.* | The quantity is more than what was consumed from this lot on this job, minus what was already returned | Enter a quantity equal to or lower than the one in the message |
| *There is no consumed quantity left to return from this lot for this project.* | Nothing from this lot was consumed on this job, or everything was already returned | Check that the lot and **Project / work order:** are correct |

---

## 14. Adjust a lot balance

**When to use it:** when the physical count does not match the system, for example because of damaged or lost material, or to correct a quantity recorded by mistake.

1. Open the lot record and click **ADJUST**.
2. In **Direction:**, choose **Increase** to add or **Decrease** to subtract.
3. Fill in **Quantity:** and **Reason:**. The reason is required.
4. Check the date and, if needed, fill in **Notes:**.
5. Click **SAVE**.

**Expected result:** you return to the lot record with the message **Consumable stock adjusted.** The adjustment appears under **Movements**.

![Balance adjustment](img/manager/manager-21-adjust.png)

![Lot movements](img/manager/manager-22-lot-movements.png)

**Common problems:** a **Decrease** adjustment cannot be greater than **On hand**.

---

## 15. Review the consumables reconciliation

**When to use it:** to confirm that each lot's balance matches its movements.

1. Open **Asset Inventory** › **Operations** and click **Reconciliation**. You can also use the **RECONCILIATION** button in **Consumables**.
2. If needed, use the filters and tick **Mismatches only** to see only the differences. Click **FILTER**.

**Expected result:** if everything matches, you see *All visible lots reconcile with their movements.* and each lot says **Reconciled**. The **Expected** column is calculated as:

> received (**Received**) + returned (**Returned**) + positive adjustments (**Adj +**) − consumed (**Consumed**) − negative adjustments (**Adj -**)

**Difference** is the gap against the actual balance (**On hand**). If a lot has a difference, tell an administrator.

![Reconciliation](img/manager/manager-23-reconciliation.png)

---

## 16. Run and export reports

**When to use it:** to send or file the status of the inventory or the material movements.

**Asset report**

1. In the sidebar, click **Reports**, or use the **REPORTS** button on the dashboard.
2. Filter by **Category**, **Status**, **Warehouse**, **Employee**, **Location** or **Search**, and click **FILTER**. **CLEAR** removes the filters.
3. Click **EXPORT CSV**, **EXPORT EXCEL** or **EXPORT PDF**.

**Material movement report**

1. Open **Consumables** and click **MOVEMENT REPORT**.
2. Filter by **Type**, **Material**, **Project** and dates, and click **FILTER**. **Project** only lists jobs that have consumables.
3. The cards at the top add up the quantities of the filtered movements: **Receipt**, **Consumption**, **Return** and **Adjustment**.
4. Click **EXPORT CSV**, **EXPORT EXCEL** or **EXPORT PDF**.

The **Consumables** list also has its own export buttons, for lot balances.

**Expected result:** a file downloads with the data of the current filter. The screen shows 10 rows per page, but the count under the title and the exported file cover every row of the filter. Reports do not include costs.

![Asset report](img/manager/manager-25-reports.png)

![Movement report](img/manager/manager-24-movement-report.png)

**Note:** the **Employee** and **Location** filters only list the staff and the location that belong to you.

---

## 17. View my own assets

**When to use it:** to see the equipment handed out to you.

1. Open **Asset Inventory** › **People** and click **My Assets**.

**Expected result:** you see your current and past assets. If you have none, you see *You have no assigned assets.* If you have a computer or tablet assigned, you can scan it from here with **Scan this computer**. If you use a company computer that is not in the list, register it with **SCAN A COMPUTER**. Both processes are explained in the employee guide. If someone transferred one of your devices to themselves by scanning it, it appears under **Transferred from you** and you can dispute it for 7 days while the device stays with that person; see the employee guide, task "Dispute a transfer". In that device's record, the **SOFTWARE** tab shows the installed programs.

![My assets](img/manager/manager-27-my-assets.png)

---

## 18. Assign the inventory number to a scanned computer

**When to use it:** when an employee in your location registered a computer with **SCAN A COMPUTER** and the device has the **Pending review** label, with no inventory number.

1. Open **Assets** and choose **Review** › **Pending review**.
2. Open the device. The record says *Assigned by scan without an inventory number. Assign one to clear the review.*
3. In **Inventory number**:
   - If codes are generated, click **GENERATE INVENTORY NUMBER**.
   - If not, type the number on the label and click **ASSIGN**.

**Expected result:** you see *Inventory number … assigned.* and **Pending review** disappears.

**Rules:**
- You can only do this for devices assigned in your location. Devices without a location ("Pending location") are handled by an administrator.
- The number must be unique. If the device already has a number, the option does not appear; to change it, ask an administrator.

---

## Glossary

| Term | Meaning |
|---|---|
| Asset | Equipment, furniture, uniform or vehicle with its own record in the inventory |
| Assignment (handover) | Record of which employee has an asset, since when and at which location |
| Central warehouse (**Central Warehouse**) | Main warehouse. You can only hand out assets that are here. |
| **Available** / **Assigned** / **Maintenance** | Available / handed out / under repair |
| Lot | Quantity of a consumable material with the same code, warehouse and provider |
| **On hand** | Current balance of the lot |
| Reconciliation | Comparison between a lot's balance and the sum of its movements |
| Pending return | Asset still held by an employee who is no longer active |

## Frequently asked questions

**Why can't I hand out an asset to someone from another location?**
You only operate within your own location. For handovers at another location, contact that location's manager or an administrator.

**I returned an item as Maintenance and now I can't find it. What happened?**
You only see the available assets in the central warehouse. Once the item is repaired, an administrator must return it to the central warehouse as available.

**Can I write off a damaged item?**
No. Return it as **Maintenance** and ask an administrator to discontinue or retire it.

**Can I delete a handover or a consumption recorded by mistake?**
No. Correct it with a new operation, as explained in **What can be undone**.

**When I open a screen I see "Access denied". What should I do?**
That screen is for administrators only. Use **GO BACK** to return to the previous screen, or **ASSET INVENTORY DASHBOARD** or **HOME** to start over. The side menu is still available.

**The ASSIGN, RETURN or REPLACE UNIFORM button does not appear.**
**ASSIGN** only appears if the asset is **Available**. **RETURN** and **REPLACE UNIFORM** only appear if the asset is handed out. **REPLACE UNIFORM** only appears on uniforms.

**Why can't I see costs?**
Costs are only visible to some authorized administrators.
