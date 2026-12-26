import Foundation
import SwiftData
import CoreData

enum V1: VersionedSchema {
    static var versionIdentifier: Schema.Version { .init(1,0,0) }
    static var models: [any PersistentModel.Type] { [Note.self] }
    @Model final class Note {
        var localID: String
        var title: String
        init(localID: String,title: String) { self.localID=localID;self.title=title }
    }
}
enum V2: VersionedSchema {
    static var versionIdentifier: Schema.Version { .init(2,0,0) }
    static var models: [any PersistentModel.Type] { [Note.self] }
    @Model final class Note {
        var localID: String
        var title: String
        var pending: Bool = false
        init(localID: String,title: String,pending: Bool=false) {
            self.localID=localID;self.title=title;self.pending=pending
        }
    }
}
enum Plan: SchemaMigrationPlan {
    static var schemas: [any VersionedSchema.Type] { [V1.self,V2.self] }
    static var stages: [MigrationStage] { [.lightweight(fromVersion: V1.self,toVersion: V2.self)] }
}

@main struct Contract {
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        guard args.count==3 else { fatalError("usage: binary seed|migrate|verify|contexts file-url-path") }
        let mode=args[1],url=URL(fileURLWithPath:args[2]);var passed=[String]()
        func check(_ name: String,_ truth: Bool) {
            precondition(truth,name);passed.append(name);print("PASS \(name)")
        }
        let config=ModelConfiguration(url:url,cloudKitDatabase:.none)
        if mode=="seed" {
            let c=try ModelContainer(for:V1.Note.self,configurations:config)
            let context=ModelContext(c);context.autosaveEnabled=false
            context.insert(V1.Note(localID:"n1",title:"Before migration"));try context.save()
            check("version1 explicit save stores fixture row",try context.fetchCount(FetchDescriptor<V1.Note>())==1)
        } else if mode=="migrate" || mode=="verify" {
            let c=try ModelContainer(for:V2.Note.self,migrationPlan:Plan.self,configurations:config)
            let context=ModelContext(c);context.autosaveEnabled=false
            let rows=try context.fetch(FetchDescriptor<V2.Note>())
            check("fresh process finds original identity after schema migration",rows.count==1 && rows[0].localID=="n1")
            check("additive migration preserves original title",rows[0].title=="Before migration")
            check("new stored property has migration default",rows[0].pending==false)
            if mode=="migrate" {
                rows[0].title="Unsaved edit";context.rollback()
                let afterRollback = ModelContext(c); afterRollback.autosaveEnabled=false
                check("rollback leaves stored title unchanged for a fresh context",try afterRollback.fetch(FetchDescriptor<V2.Note>())[0].title=="Before migration")
                context.insert(V2.Note(localID:"temporary",title:"Not accepted"))
                context.rollback()
                check("rollback discards pending insert",try context.fetchCount(FetchDescriptor<V2.Note>())==1)
            }
        } else if mode=="contexts" {
            let c=try ModelContainer(for:V2.Note.self,configurations:config)
            let writer=ModelContext(c),reader=ModelContext(c)
            writer.autosaveEnabled=false;reader.autosaveEnabled=false
            writer.insert(V2.Note(localID:"local",title:"Visible locally",pending:true))
            check("writer fetch includes its unsaved inserted model",try writer.fetchCount(FetchDescriptor<V2.Note>())==1)
            check("independent context cannot fetch unsaved insertion",try reader.fetchCount(FetchDescriptor<V2.Note>())==0)
            try writer.save()
            let fresh=ModelContext(c);fresh.autosaveEnabled=false
            check("fresh context fetches explicitly saved row",try fresh.fetchCount(FetchDescriptor<V2.Note>())==1)
            let row=try fresh.fetch(FetchDescriptor<V2.Note>())[0]
            check("saved pending marker is not server acknowledgement",row.pending)
        } else { fatalError("unknown fixture mode") }
        let data=try JSONSerialization.data(withJSONObject:["mode":mode,"checks":passed.count,"passed":passed,"scope":"Actual local SwiftData/SQLite,explicit CloudKit none,autosave disabled; fresh-process migration via caller. No iOS device,SwiftUI observation,server sync or power-loss claim."],options:[.prettyPrinted,.sortedKeys])
        print(String(decoding:data,as:UTF8.self))
    }
}
