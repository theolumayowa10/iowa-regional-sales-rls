# Row-level security

## How it works

The model has one role, `Regional manager`. Its rules look up the signed-in email in the `User access` table and keep only the regions listed for that email.

| Table | Rule |
| --- | --- |
| `Region` | Keep the regions listed for the signed-in email. The filter flows from Region to County to Sales |
| `Store` | Keep the stores in those regions, so store names from other regions do not show |
| `User access` | Keep only the signed-in person's own rows |

```dax
VAR allowed =
    CALCULATETABLE (
        VALUES ( 'User access'[RegionKey] ),
        'User access'[UserEmail] = USERPRINCIPALNAME ()
    )
RETURN
    Region[RegionKey] IN allowed
```

An email that is not in the table matches no region, so that person sees no sales.

## Who sees what

| Demo account | Regions |
| --- | --- |
| executive@example.com | All nine |
| manager.central@example.com | Central |
| manager.eastcentral@example.com | East Central |
| manager.northcentral@example.com | North Central |
| manager.northeast@example.com | Northeast |
| manager.northwest@example.com | Northwest |
| manager.south@example.com | Southeast and South Central |
| manager.west@example.com | Southwest and West Central |

To change access, edit `powerbi/data/user_access.csv` and refresh.

## What every manager can see

- **The state total by month**, in the `State benchmark` table. It is left open on purpose, so that a manager can compare their region with the state. It holds no regional figures.
- **The list of products and categories.** Product names are not secret here, so the "All Products" count is the same for everyone. Sales are still filtered.

## How it was tested

In Power BI Desktop, with **Modeling > View as**:

| Test | Report | Result |
| --- | --- | --- |
| East Central manager, all three pages | Light | Only East Central shows, and the figures match a separate calculation |
| East Central manager, first page | Dark | Only East Central shows: $99.88 M, +1.0%, 488 stores |

The dark and light reports share one data model, so the same rules apply to both. The other accounts were not each opened in Power BI.

## Before using it for real

- Replace the demo emails with real sign-in names, publish the report, and add people to the role in the Power BI service.
- Give readers **Viewer** access. Row-level security does not apply to workspace admins, members or contributors.
- Do not use **Publish to web**. It does not support row-level security.
