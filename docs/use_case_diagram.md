# UML use-case diagram

```mermaid
flowchart LR
  Student([Student])
  Staff([Support staff])
  Admin([Administrator])
  subgraph Portal[Student Support Portal]
    U1((Register and sign in))
    U2((Manage profile))
    U3((Submit case and documents))
    U4((Track case and reply))
    U5((Read public messages))
    U6((View assigned cases))
    U7((Change status and priority))
    U8((Request student information))
    U9((Add private note))
    U10((Manage users and staff))
    U11((Manage categories))
    U12((Assign and review all cases))
    U13((View analytics and audit log))
  end
  Student --> U1
  Student --> U2
  Student --> U3
  Student --> U4
  Student --> U5
  Staff --> U1
  Staff --> U6
  Staff --> U7
  Staff --> U8
  Staff --> U9
  Admin --> U1
  Admin --> U10
  Admin --> U11
  Admin --> U12
  Admin --> U13
  Admin --> U7
```
