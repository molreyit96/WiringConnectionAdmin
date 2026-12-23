# User guide: Asset inventory for supervisors

This guide is for the supervisor of a location. You can **look up** the inventory of your location: assets, handovers, uniforms, vehicles, consumables and reports. You cannot record or change anything.

Button, menu and field names are written exactly as they appear on screen. Buttons are shown in capital letters, for example **FILTER** or **EXPORT PDF**.

## Before you start

- Sign in with your username and password. The inventory menu is in the left sidebar, under **Asset Inventory**.
- You see the information for **your location**, the one shown next to your name at the top of the screen. You also see the assets **available in the central warehouse** (**Central Warehouse**).
- You do not see costs, providers or the inventory setup.
- You cannot hand out, take back or move assets, or record consumption. For those operations, contact your location manager or an inventory administrator.
- Because you only look things up, nothing you do on these screens changes the inventory.
- Lists show up to 10 rows per page. When there are more, use **Previous**, the page numbers or **Next** below the table. The line *Showing 1–10 of N* tells you how many rows there are in total.

## Task index

1. [View the inventory dashboard](#1-view-the-inventory-dashboard)
2. [Find an asset and view its record](#2-find-an-asset-and-view-its-record)
3. [Download the technical sheet of a computer or tablet](#3-download-the-technical-sheet-of-a-computer-or-tablet)
4. [View handovers, history and pending returns](#4-view-handovers-history-and-pending-returns)
5. [View uniforms](#5-view-uniforms)
6. [View vehicles and documents about to expire](#6-view-vehicles-and-documents-about-to-expire)
7. [View consumables and low stock](#7-view-consumables-and-low-stock)
8. [Review the consumables reconciliation and movements](#8-review-the-consumables-reconciliation-and-movements)
9. [Run and export reports](#9-run-and-export-reports)
10. [View my own assets and scan my computer](#10-view-my-own-assets-and-scan-my-computer)

---

## 1. View the inventory dashboard

**When to use it:** to see the status of your location's inventory at a glance.

1. In the sidebar, open **Asset Inventory** and click **Dashboard**.
2. The line under the title tells you which data you see, for example *Showing UAT South and available stock in central warehouses.*
3. Check the summary cards **Assets**, **Available**, **Assigned**, **Discontinued / retired**, **Active assignments** and **Pending returns**. Click a card to open the list behind that number.
4. In **Pending returns**, the **Terminated** column shows the employee's termination date and how many days have passed since then.
5. Use **VIEW ALL** in **Recent active assignments** or in **Pending returns** to see the full lists.

**Expected result:** you see the figures for your location and for the central warehouse.

![Supervisor dashboard](img/supervisor/supervisor-01-dashboard.png)

---

## 2. Find an asset and view its record

**When to use it:** to know where a piece of equipment is, who has it and what has happened to it.

1. Open **Asset Inventory** › **Inventory** and click **Assets**.
2. If needed, choose **Category**, **Status**, **Warehouse** or **Review**. In **Status**, **Discontinued / retired** shows both kinds of written-off assets.
3. In **Search**, type the name, the inventory number or the serial number.
4. Click **FILTER**.
5. Click the asset name.

**Expected result:** the asset record opens with three tabs:
- **GENERAL**: details, handovers and warehouse movements.
- **TECHNICAL**: technical data, for computers and tablets only.
- **HISTORY**: versions and changes.

Computers and tablets assigned to you also show the **SOFTWARE** tab, with the installed programs. It does not appear on the other devices at your location.

The record has no edit or handover buttons, only **CLOSE**.

![Asset list](img/supervisor/supervisor-02-asset-list.png)

![Asset record](img/supervisor/supervisor-03-asset-detail.png)

**Common problems**

| Problem | Solution |
|---|---|
| I cannot find an asset | You only see the assets handed out at your location and the assets available in the central warehouse |

---

## 3. Download the technical sheet of a computer or tablet

**When to use it:** to look up or share a device's specifications: operating system, processor, memory, disks and network.

1. Open the record of the computer or tablet (task 2).
2. Click the **TECHNICAL** tab.
3. Click **EXPORT PDF**.

**Expected result:** a PDF with the technical sheet downloads. If the fields show "—", the device has not been scanned yet. The person it is assigned to can scan it from **My Assets** (task 10).

![Technical tab](img/supervisor/supervisor-04-technical-tab.png)

---

## 4. View handovers, history and pending returns

**When to use it:** to know what each person at your location has and what still needs to be recovered.

1. Open **Asset Inventory** › **Operations** and click **Assignments**.
2. Choose a tab:
   - **ACTIVE**: current handovers.
   - **PENDING RETURNS**: assets still held by employees who are no longer active. The **Termination date** column shows the leaving date.
   - **HISTORY**: handovers already closed.

**Expected result:** you see the lists for your location. The rows have no return or reassign buttons.

![Handovers](img/supervisor/supervisor-05-assignments.png)

If an asset is under **PENDING RETURNS**, tell your location manager so they can record the return once it is recovered.

---

## 5. View uniforms

**When to use it:** to see available and handed-out garments, with their size and lot.

1. Open **Asset Inventory** › **Inventory** and click **Uniforms**.
2. If needed, filter by **Status** or type in **Search**, and click **FILTER**.

**Expected result:** you see each garment's code, name, garment and size (**Garment / Size**), lot, warehouse and status.

---

## 6. View vehicles and documents about to expire

**When to use it:** to check mileage and anticipate the expiry of the SOAT, the technomechanical inspection or the insurance.

1. Open **Asset Inventory** › **Inventory** and click **Vehicles**.
2. To see only vehicles with documents about to expire, choose **Next 30 days**, **Next 60 days** or **Next 90 days** in **Documents due**.
3. Click **FILTER**.

**Expected result:** the **Documents** column shows each document with the days left, for example *SOAT 14d*.

![Vehicles](img/supervisor/supervisor-06-vehicles.png)

If a document is about to expire, tell your location manager or an administrator.

---

## 7. View consumables and low stock

**When to use it:** to see the material balances for the jobs at your location.

1. Open **Asset Inventory** › **Inventory** and click **Consumables**.
2. Filter by **Material**, **Warehouse**, **Provider**, **Project** or **Search**. **Project** only lists jobs that have consumables. Tick **Low stock only** to see only lots with a low balance.
3. Click **FILTER**.
4. To see a lot's movements, click the material name.

**Expected result:** you see the lots for the jobs at your location, with their balance (**On hand**) and minimum (**Min**). If there are none, you see *No consumable lots found.*

![Consumables](img/supervisor/supervisor-07-consumables.png)

**Common problems**

| Problem | Solution |
|---|---|
| A lot that is in the warehouse does not appear | You only see lots linked to a job at your location. A lot without a job is not shown. Ask an administrator. |

---

## 8. Review the consumables reconciliation and movements

**When to use it:** to confirm that balances match and to see what was received, consumed, returned or adjusted.

1. In **Consumables**, click **RECONCILIATION**. It is also under **Asset Inventory** › **Operations** › **Reconciliation**.
2. Tick **Mismatches only** to see only lots with differences, and click **FILTER**.
3. To see the movements, click **MOVEMENT REPORT**. Filter by **Type**, **Material**, **Project** or dates. The cards at the top add up the quantities of the filtered movements: **Receipt**, **Consumption**, **Return** and **Adjustment**.

**Expected result:** if everything matches, you see *All visible lots reconcile with their movements.* If a lot shows a difference, tell your location manager.

![Reconciliation](img/supervisor/supervisor-08-reconciliation.png)

---

## 9. Run and export reports

**When to use it:** to send or file the status of the inventory.

1. In the sidebar, click **Reports**, or use the **REPORTS** button on the dashboard.
2. Filter by **Category**, **Status**, **Warehouse**, **Employee**, **Location** or **Search**, and click **FILTER**. **CLEAR** removes the filters.
3. Click **EXPORT CSV**, **EXPORT EXCEL** or **EXPORT PDF**.

The **Consumables** and **MOVEMENT REPORT** lists also have **EXPORT CSV**, **EXPORT EXCEL** and **EXPORT PDF** buttons.

**Expected result:** a file downloads with the data of the current filter, without costs. The screen shows 10 rows per page, but the count under the title and the exported file cover every row of the filter.

![Reports](img/supervisor/supervisor-09-reports.png)

---

## 10. View my own assets and scan my computer

**When to use it:** to see the equipment handed out to you and keep your computer or tablet's technical sheet up to date.

1. Open **Asset Inventory** › **People** and click **My Assets**.
2. Check your current and past assets.
3. If you have a computer or tablet assigned, the **Technical sheet** column shows **SCAN THIS COMPUTER**. The full process is explained in the employee guide, in the task "Scan my computer".
4. In the record of your computer or tablet, the **SOFTWARE** tab shows the installed programs.
5. If you use a company computer that is not in the list, register it with **SCAN A COMPUTER**, in the **Computer not in your list?** card. It is explained in the employee guide, in the task "Scan a computer that is not in my list".
6. If someone transferred one of your devices to themselves by scanning it, it appears under **Transferred from you**. You can dispute it for 7 days while the device stays with that person. It is explained in the employee guide, in the task "Dispute a transfer".

![My assets](img/supervisor/supervisor-10-my-assets.png)

---

## Glossary

| Term | Meaning |
|---|---|
| Asset | Equipment, furniture, uniform or vehicle with its own record in the inventory |
| Handover (assignment) | Record of which employee has an asset and since when |
| Central warehouse (**Central Warehouse**) | Main warehouse from which handovers are made |
| **Available** / **Assigned** / **Maintenance** | Available / handed out / under repair |
| Pending return | Asset still held by an employee who is no longer active |
| Lot | Quantity of a consumable material with the same code, warehouse and provider |
| **On hand** | Current balance of a lot |
| Reconciliation | Comparison between a lot's balance and the sum of its movements |

## Frequently asked questions

**Can I hand out or take back equipment?**
No. Ask your location manager or an administrator.

**When I open a screen I see "Access denied". What should I do?**
That screen is for people who record operations. Use **GO BACK** to return to the previous screen, or **ASSET INVENTORY DASHBOARD** or **HOME** to start over. The side menu is still available.

**Why do I see available assets that are not from my location?**
All supervisors and managers see the available assets in the central warehouse, because handovers are made from there.

**Why can't I see costs?**
Costs are only visible to some authorized administrators.
