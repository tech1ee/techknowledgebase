import Foundation
import CoreData
import Synchronization

final class Checks: Sendable {
    private let state = Mutex<[String]>([])
    nonisolated func check(_ name: String, _ truth: Bool) {
        precondition(truth,name)
        state.withLock { $0.append(name) }
        print("PASS \(name)")
    }
    nonisolated func snapshot() -> [String] { state.withLock { $0 } }
}


@main struct Contract {
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==2 else { fatalError("usage: binary private-store-path") }
        let entity=NSEntityDescription();entity.name="Note";entity.managedObjectClassName="NSManagedObject"
        let identifier=NSAttributeDescription();identifier.name="localID";identifier.attributeType = .stringAttributeType;identifier.isOptional=false
        let title=NSAttributeDescription();title.name="title";title.attributeType = .stringAttributeType;title.isOptional=false
        entity.properties=[identifier,title]
        let model=NSManagedObjectModel();model.entities=[entity]
        let coordinator=NSPersistentStoreCoordinator(managedObjectModel:model)
        let store=try coordinator.addPersistentStore(ofType:NSSQLiteStoreType,configurationName:nil,at:URL(fileURLWithPath:CommandLine.arguments[1]),options:[NSPersistentHistoryTrackingKey:true])
        let parent=NSManagedObjectContext(concurrencyType:.privateQueueConcurrencyType);parent.persistentStoreCoordinator=coordinator
        let child=NSManagedObjectContext(concurrencyType:.privateQueueConcurrencyType);child.parent=parent
        let reader=NSManagedObjectContext(concurrencyType:.privateQueueConcurrencyType);reader.persistentStoreCoordinator=coordinator
        let recorder = Checks()
        recorder.check("fixture uses a private SQLite persistent store",store.type==NSSQLiteStoreType)
        try child.performAndWait {
            let note=NSEntityDescription.insertNewObject(forEntityName:"Note",into:child)
            note.setValue("n1",forKey:"localID");note.setValue("Original",forKey:"title")
            recorder.check("new managed object begins with temporary identity",note.objectID.isTemporaryID)
            try child.save()
        }
        parent.performAndWait {recorder.check("child save creates parent pending changes",parent.hasChanges)}
        try reader.performAndWait {
            recorder.check("independent store context does not see parent unsaved changes",try reader.count(for:NSFetchRequest<NSFetchRequestResult>(entityName:"Note"))==0)
        }
        try parent.performAndWait {try parent.save()}
        let savedID = try parent.performAndWait {
            let note=try parent.fetch(NSFetchRequest<NSManagedObject>(entityName:"Note"))[0]
            recorder.check("store save gives a permanent managed-object identity",!note.objectID.isTemporaryID)
            note.setValue("Unsaved",forKey:"title");parent.rollback()
            recorder.check("context rollback restores stored title",note.value(forKey:"title") as? String=="Original")
            return note.objectID
        }
        try reader.performAndWait {
            reader.reset()
            let note=try reader.existingObject(with:savedID)
            recorder.check("object ID resolves on another context queue",note.value(forKey:"localID") as? String=="n1")
            recorder.check("fresh read sees root-saved title",note.value(forKey:"title") as? String=="Original")
            note.setValue(nil,forKey:"title")
            do {try reader.save();fatalError("invalid save accepted")}
            catch {recorder.check("required-value validation rejects save",(error as NSError).domain==NSCocoaErrorDomain && (error as NSError).code==NSValidationMissingMandatoryPropertyError)}
            reader.rollback()
            recorder.check("failed-save rollback preserves original stored value",note.value(forKey:"title") as? String=="Original")
            let request=NSPersistentHistoryChangeRequest.fetchHistory(after:Date.distantPast)
            let result=try reader.execute(request) as! NSPersistentHistoryResult
            recorder.check("enabled persistent history exposes committed transaction",!(result.result as? [NSPersistentHistoryTransaction] ?? []).isEmpty)
        }
        child.performAndWait {child.reset()};parent.performAndWait {parent.reset()};reader.performAndWait {reader.reset()}
        try coordinator.remove(store)
        let passed = recorder.snapshot()
        let data=try JSONSerialization.data(withJSONObject:["checks":passed.count,"passed":passed,"scope":"Actual private SQLite Core Data store;queue-confined child/parent saves,object-ID transfer,validation,rollback,persistent history. No UI observation,background scheduler,CloudKit,iOS device or power-loss claim."],options:[.prettyPrinted,.sortedKeys])
        print(String(decoding:data,as:UTF8.self))
    }
}
