# LibraTrack Schema Version Log

## v1.1.0 — Role-Based Access Control & Dual-Portal Authentication
- Added **`admins`** collection with strict `$jsonSchema` validation (`name`, `email`, `passwordHash`, `role: "admin"`, optional `title`, `phone`, `bio`, `createdAt`) and unique index `{ email: 1 }`.
- Extended **`members`** validator with optional `passwordHash`, `role: "student"`, and `bio` properties for Student/Borrower self-registration and profile settings.

## v1.0.0 — Initial Schema, Validation Rules, and Indexes

### Collections
1. **`categories`**
   - Fields: `name` (string, required), `description` (string)
   - Indexes: `{ name: 1 }` (unique)

2. **`books`**
   - Fields: `title`, `author`, `ISBN`, `categoryId` (ObjectId ref `categories`), `category` (denormalized display name), `totalCopies` (int >= 0), `availableCopies` (int >= 0)
   - Cross-field validator: `$expr: { $lte: ["$availableCopies", "$totalCopies"] }`
   - Indexes: `{ ISBN: 1 }` (unique), `{ title: 1 }`, `{ categoryId: 1, availableCopies: 1 }`

3. **`members`**
   - Fields: `name`, `registrationNo`, `email`, `department`, `phone`
   - Indexes: `{ registrationNo: 1 }` (unique), `{ email: 1 }` (unique)

4. **`borrowRecords`**
   - Fields: `memberId` (ObjectId), `bookId` (ObjectId), `issueDate` (date), `dueDate` (date), `returnDate` (date or null), `status` (`"Issued"` | `"Returned"`)
   - Indexes: `{ memberId: 1, status: 1 }`, `{ bookId: 1, issueDate: -1 }`
