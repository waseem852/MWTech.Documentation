using System.Reflection;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 2) throw new ArgumentException("Supply a private assembly-input JSON manifest and a private output JSON path.");
var inputs = JsonSerializer.Deserialize<AssemblyInput[]>(File.ReadAllText(args[0])) ?? throw new InvalidDataException("Assembly input manifest missing.");
if (inputs.Length == 0 || inputs.Select(x => x.PackageId).Distinct(StringComparer.Ordinal).Count() != inputs.Length)
    throw new InvalidDataException("Primary package identities must be nonempty and unique.");
var results = inputs.Select(Inspect).ToArray();
File.WriteAllText(args[1], JsonSerializer.Serialize(results, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"Inspected {results.Length} selected assemblies using public/protected PE metadata only; no method body or runtime type loading.");

static object Inspect(AssemblyInput input)
{
    var bytes = File.ReadAllBytes(input.AssemblyPath);
    var hash = Convert.ToHexString(SHA256.HashData(bytes));
    if (!string.Equals(hash, input.Sha256, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Input assembly hash differs from its package extraction receipt.");
    using var reader = new PEReader(new MemoryStream(bytes));
    if (!reader.HasMetadata) throw new InvalidDataException("Input is not a managed assembly.");
    var metadata = reader.GetMetadataReader();
    var types = metadata.TypeDefinitions.Where(VisibleType).Select(handle =>
    {
        var definition = metadata.GetTypeDefinition(handle);
        var methods = definition.GetMethods().Select(x => metadata.GetMethodDefinition(x)).Where(VisibleMethod).ToArray();
        var members = new List<object>();
        foreach (var method in methods)
        {
            var name = metadata.GetString(method.Name);
            if ((method.Attributes & MethodAttributes.SpecialName) != 0 && (name.StartsWith("get_", StringComparison.Ordinal) || name.StartsWith("set_", StringComparison.Ordinal) || name.StartsWith("add_", StringComparison.Ordinal) || name.StartsWith("remove_", StringComparison.Ordinal))) continue;
            members.Add(new { kind = name == ".ctor" ? "Constructor" : "Method", name, generic_arity = method.GetGenericParameters().Count, parameter_count = method.GetParameters().Count(x => metadata.GetParameter(x).SequenceNumber != 0), access = (method.Attributes & MethodAttributes.MemberAccessMask).ToString() });
        }
        foreach (var propertyHandle in definition.GetProperties())
        {
            var property = metadata.GetPropertyDefinition(propertyHandle);
            var accessors = property.GetAccessors();
            if (VisibleAccessor(accessors.Getter) || VisibleAccessor(accessors.Setter)) members.Add(new { kind = "Property", name = metadata.GetString(property.Name) });
        }
        foreach (var fieldHandle in definition.GetFields())
        {
            var field = metadata.GetFieldDefinition(fieldHandle);
            var access = field.Attributes & FieldAttributes.FieldAccessMask;
            if (access is FieldAttributes.Public or FieldAttributes.Family or FieldAttributes.FamORAssem) members.Add(new { kind = "Field", name = metadata.GetString(field.Name) });
        }
        foreach (var eventHandle in definition.GetEvents())
        {
            var @event = metadata.GetEventDefinition(eventHandle);
            var accessors = @event.GetAccessors();
            if (VisibleAccessor(accessors.Adder) || VisibleAccessor(accessors.Remover) || VisibleAccessor(accessors.Raiser)) members.Add(new { kind = "Event", name = metadata.GetString(@event.Name) });
        }
        var bindings = definition.GetMethodImplementations().Select(bindingHandle =>
        {
            var binding = metadata.GetMethodImplementation(bindingHandle);
            if (binding.MethodBody.Kind != HandleKind.MethodDefinition || binding.MethodDeclaration.Kind != HandleKind.MemberReference)
                return new { body_name = "", body_access = "", interface_name = "", declaration_name = "" };
            var body = metadata.GetMethodDefinition((MethodDefinitionHandle)binding.MethodBody);
            var declaration = metadata.GetMemberReference((MemberReferenceHandle)binding.MethodDeclaration);
            var interfaceName = "";
            if (declaration.Parent.Kind == HandleKind.TypeReference)
            {
                var reference = metadata.GetTypeReference((TypeReferenceHandle)declaration.Parent);
                interfaceName = metadata.GetString(reference.Namespace) + "." + metadata.GetString(reference.Name);
            }
            return new { body_name = metadata.GetString(body.Name), body_access = (body.Attributes & MethodAttributes.MemberAccessMask).ToString(), interface_name = interfaceName, declaration_name = metadata.GetString(declaration.Name) };
        }).ToArray();
        return new { uid = TypeName(handle), visibility = (definition.Attributes & TypeAttributes.VisibilityMask).ToString(), members, explicit_interface_bindings = bindings };
    }).OrderBy(x => x.uid, StringComparer.Ordinal).ToArray();
    return new { package_id = input.PackageId, version = input.Version, framework = input.Framework, assembly_name = metadata.GetString(metadata.GetAssemblyDefinition().Name), sha256 = hash, types, limitations = new[] { "Public/protected declared PE metadata only; inherited members are not repeated.", "Counts include synthesized public members. DocFX filtering differences must be disclosed, not assumed equivalent.", "No IL method bodies, source, PDBs or provider implementation are inspected." } };

    bool VisibleType(TypeDefinitionHandle handle)
    {
        var type = metadata.GetTypeDefinition(handle);
        var parent = type.GetDeclaringType();
        var visibility = type.Attributes & TypeAttributes.VisibilityMask;
        return parent.IsNil ? visibility == TypeAttributes.Public : visibility is TypeAttributes.NestedPublic or TypeAttributes.NestedFamily or TypeAttributes.NestedFamORAssem && VisibleType(parent);
    }
    static bool VisibleMethod(MethodDefinition method) => (method.Attributes & MethodAttributes.MemberAccessMask) is MethodAttributes.Public or MethodAttributes.Family or MethodAttributes.FamORAssem;
    bool VisibleAccessor(MethodDefinitionHandle handle) => !handle.IsNil && VisibleMethod(metadata.GetMethodDefinition(handle));
    string TypeName(TypeDefinitionHandle handle)
    {
        var type = metadata.GetTypeDefinition(handle);
        var name = metadata.GetString(type.Name);
        var parent = type.GetDeclaringType();
        if (!parent.IsNil) return TypeName(parent) + "." + name;
        var ns = metadata.GetString(type.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }
}

internal sealed record AssemblyInput(string PackageId, string Version, string Framework, string AssemblyPath, string Sha256);